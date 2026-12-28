//! `strehl merge` — the estimation merge on real frames.
//!
//! This is the thing the project exists to build, wired to data. Where
//! `strehl stack` selects one frame per pixel (and is therefore the defect),
//! this regularises the focus field, elects a winner from the regularised
//! field, and then **averages every frame the calibrated noise model cannot
//! distinguish from that winner**.
//!
//! # Why two passes over the frames
//!
//! The gate compares each frame's regularised response against the winner's,
//! and the winner is not known until every frame has been seen. A single-pass
//! fold would have to carry per-pixel state that grows with the acceptance set.
//! Decode is 0.91 s warm (fact 33), so a second pass is the cheaper of the two
//! and it keeps peak memory O(workers). Pass two recomputes each frame's focus
//! field rather than caching it; caching would be O(frames) planes.
//!
//! # Why the whole gate sweep runs in one invocation
//!
//! The gate threshold is the merge's one free parameter and it is deliberately
//! unmeasured (question 90). Its calibration target is fact 212's `nwide = 3`.
//! Decode dominates pass two, so folding the same decoded frame into several
//! `Estimator`s at different thresholds costs almost nothing beyond the extra
//! accumulator memory — one run yields the whole calibration curve instead of
//! one point per decode budget. The worker plan is told about the accumulator
//! count so the budget still binds.
//!
//! # What is measured here
//!
//! Two acceptance invariants, and they are a **pair**. Fact 19 measured a plain
//! mean at 0.534x the single-frame noise; fact 24 measured that the same plain
//! mean collapses detail-region gradient by 58%. Either number alone can be won
//! trivially by a merge that is wrong in the other direction, so the report
//! prints them together and neither is a result on its own.

use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Instant;

use anyhow::{Context, Result, bail, ensure};
use rayon::{ThreadPoolBuilder, prelude::*};
use strehl_core::align::Resampler;
use strehl_core::clip::{CONTAINER_MAX_DN, ClipCensus};
use strehl_core::color::{self, AppliedExposure, Exposure};
use strehl_core::edgeaware::{self, BimodalStats, LayerSupport};
use strehl_core::flat_ratio::{self, FrameFlat};
use strehl_core::focus::FocusField;
use strehl_core::merge::{
    Estimator, FOCUS_NOISE_SD, FocusStats, Gate, REGULARISER_RADIUS, REGULARISER_WIDTH, regularise,
    regularise_at, regularise_guided, regularise_layered,
};
use strehl_core::noise::{Levels, NoiseModel};
use strehl_core::photometric::{self, Flux, PhotometricMap, PhotometricMode};
use strehl_core::plane::{PlaneGeometry, QuadSource, green_luma_with_clip};
use strehl_core::profile;
use strehl_core::pyramid::{
    AdmissionMode, BandMerge, BaseBand, FrameWorkspace, LevelSize, MergeConfig, SelectMode,
    Workspace, level_sizes, luma_variance,
};
use strehl_core::stack::{DEFAULT_SPECKLE_TOLERANCE as SPECKLE_TOLERANCE, speckle_fraction};
use strehl_core::through_focus::{
    ConfidenceVector, FINE_FOCUS_NOISE_SD, FLAG_BIMODAL, FLAG_BRACKET_BOUNDARY,
    FLAG_SCALE_DISAGREEMENT, PEAK_SEPARATION, STATS_RADIUS, ThroughFocus, do_not_trust_mask,
    shuffled_indices,
};
use strehl_core::warpmap::{FrameWarp, StackIdentity, WarpMap};
use strehl_core::{CfaPlane, Error};
use strehl_raw::Frame;

use crate::align_cmd::{self, WarpScratch};
use crate::image_out;

#[path = "merge_cmd/axial-colour.rs"]
mod axial_colour;
#[path = "merge_cmd/coarse-evidence.rs"]
pub(crate) mod coarse_evidence;
#[path = "merge_cmd/colour-carry.rs"]
mod colour_carry;
#[path = "merge_cmd/colour-components.rs"]
pub(crate) mod colour_components;
#[path = "merge_cmd/decode-ahead.rs"]
mod decode_ahead;
#[path = "merge_cmd/depth-guide.rs"]
mod depth_guide;
pub(crate) mod dump;
#[path = "merge_cmd/focus-evidence.rs"]
pub(crate) mod focus_evidence;
#[path = "merge_cmd/fold-trace.rs"]
pub(crate) mod fold_trace;
#[path = "merge_cmd/frame-refine.rs"]
mod frame_refine;
#[path = "merge_cmd/fusion-calibrated.rs"]
mod fusion_calibrated;
pub(crate) mod gatefloor;
#[path = "merge_cmd/glint-layer.rs"]
mod glint_layer;
#[path = "merge_cmd/glint-spare.rs"]
mod glint_spare;
#[path = "merge_cmd/gpu-lost.rs"]
pub(crate) mod gpu_lost;
pub(crate) mod halo;
#[path = "merge_cmd/member-plan.rs"]
mod member_plan;
#[path = "merge_cmd/one-exposure.rs"]
mod one_exposure;
#[path = "merge_cmd/optical-restore.rs"]
mod optical_restore;
/// `stack --detail` (plan D2).
pub(crate) use optical_restore::{DETAIL_ENV, Detail};
pub(crate) mod pits;
#[path = "merge_cmd/placement-check.rs"]
mod placement_check;
#[path = "merge_cmd/region-only.rs"]
mod region_only;
#[path = "merge_cmd/region-repair.rs"]
mod region_repair;
#[path = "merge_cmd/restore-from.rs"]
pub(crate) mod restore_from;
#[path = "merge_cmd/self-flat.rs"]
mod self_flat;
#[path = "merge_cmd/sensor-master.rs"]
pub(crate) mod sensor_master;
#[cfg(feature = "multi-stack")]
#[path = "session-consumer.rs"]
pub(crate) mod session_consumer;
#[cfg(feature = "temporal-energy")]
#[path = "merge_cmd/temporal-cpu.rs"]
mod temporal_cpu;
#[path = "merge_cmd/window.rs"]
pub(crate) mod window;
#[path = "merge_cmd/window-shots.rs"]
pub(crate) mod window_shots;
#[cfg(feature = "native-boundary-radiance")]
pub(crate) mod native_boundary_radiance {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-boundary-radiance/implementation.rs"
    ));
}
#[cfg(feature = "native-pyramid-profile")]
mod native_pyramid_profile {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-pyramid-profile/implementation.rs"
    ));
}
#[cfg(feature = "native-signed-black")]
mod native_signed_black {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-signed-black/implementation.rs"
    ));
}
#[cfg(test)]
#[path = "merge_cmd/production-truth.rs"]
mod production_truth;

#[cfg(test)]
#[path = "merge-ui-observer-tests.rs"]
mod ui_observer_tests;

#[cfg(test)]
pub(crate) mod native_sensor_transfer {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-sensor-transfer/source/native-adapter.rs"
    ));
}
#[cfg(test)]
#[path = "merge_cmd/known-scene-benchmark.rs"]
mod known_scene_benchmark;
#[cfg(all(test, feature = "spatial-noise-floor"))]
// Preserve archived numerical fixtures and their explicit reference loops/ranges.
// These four style allowances apply only to this experimental test include tree.
#[allow(
    clippy::needless_range_loop,
    clippy::manual_is_multiple_of,
    clippy::manual_range_contains,
    clippy::chunks_exact_to_as_chunks
)]
mod noise_floor_gather {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/rea-a7c2-2026-10-24-c/noise-floor-gather.rs"
    ));
    mod reconstruction {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/rea-a7c2-2026-10-24-c/noise-floor-reconstruction.rs"
        ));
        #[cfg(feature = "temporal-energy")]
        mod temporal_d {
            include!(concat!(
                env!("CARGO_MANIFEST_DIR"),
                "/../../experiments/rea-a7c2-2026-10-24-d/temporal-finish.rs"
            ));
            mod normal_cpu {
                include!(concat!(
                    env!("CARGO_MANIFEST_DIR"),
                    "/../../experiments/rea-a7c2-2026-10-24-d/normal-cpu-fixture.rs"
                ));
            }
        }
    }
}
use crate::stack::{
    MEMORY_BUDGET_BYTES, Roi, flat_roi_stats, mean_and_sigma, provenance_line, report_hp_reference,
    roi_green, srgb_encode,
};

/// A region-only repair's original: the linear master and the photograph an
/// earlier render of the same stack wrote (implementation plan E4).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RegionOnly {
    pub master: PathBuf,
    pub photo: PathBuf,
}

pub struct MergeOptions {
    pub dir: PathBuf,
    pub out: Option<PathBuf>,
    pub linear_master: Option<PathBuf>,
    pub sensor_master: sensor_master::Request,
    pub region_recipe: Option<PathBuf>,
    /// Rebuild only `region_recipe`'s regions against this original.
    pub region_only: Option<RegionOnly>,
    pub limit: Option<usize>,
    /// Apply the sRGB transfer curve **and** the camera's colour matrix.
    /// For looking at, NOT for measuring.
    pub srgb: bool,
    /// Which colour space the output should land in, resolved from `--srgb` /
    /// `--linear-srgb` in `main.rs` so that the two flags cannot disagree.
    ///
    /// **This is the conduit for `--linear-srgb` and nothing reads it yet.**
    /// It is deliberately additive: it exists so the flag is parsed, validated
    /// and carried to this struct without any colour decision being taken
    /// inside the merge code. [`image_out::OutputSpace`] answers the two
    /// questions the write path needs -- `wants_matrix()` and
    /// `applies_curve()` -- which before this were welded together as a bare
    /// `if srgb`, and that weld is why there was no way to ask for a stated
    /// colorimetric space that is still linear.
    ///
    /// `srgb` above is retained and still authoritative for every existing
    /// call site, so this field changes no behaviour until it is read.
    pub space: image_out::OutputSpace,
    /// Emit at full sensor resolution, demosaiced, rather than binned 2x2.
    ///
    /// Interpolated output. Legitimate to look at and to measure *colour* on;
    /// not legitimate to measure *resolution* on, because some of the detail
    /// in it was inferred rather than recorded.
    pub demosaic: bool,
    /// Explicit exposure for the viewing render, in stops. Requires `srgb`.
    ///
    /// `0.0` is **no exposure at all**, not "a gain of one": it resolves to
    /// [`Exposure::None`] and the writer's arithmetic is then exactly what it
    /// was before M100 existed.
    pub exposure: f32,
    /// Choose the exposure from the merged image instead, and print the choice.
    /// Requires `srgb`, and refuses to combine with a non-zero `exposure`.
    pub auto_exposure: bool,
    /// One or more gate thresholds, in units of the combined focus noise. Every
    /// one is folded in the same pass two.
    pub gates: Vec<f32>,
    /// Registered id of the focus operator to elect on, or `None` for the
    /// shipped one.
    ///
    /// `None` and `Some("tenengrad-w13")` are NOT the same run and must not be
    /// collapsed into one. `None` takes `FOCUS_NOISE_SD` -- the compiled-in
    /// 0.015214 the byte-freezes were baselined against -- while any `Some`
    /// takes the scale the host MEASURES at registration, which for that same
    /// operator is 0.0152113. The two differ in the fourth significant figure,
    /// and a gate is a multiplier on exactly that number.
    pub focus: Option<String>,
    pub flat_roi: Option<Roi>,
    pub detail_roi: Option<Roi>,
    /// Also write the **election map**: the per-pixel index of the frame that
    /// won pass one, as a single-channel 16-bit TIFF. Debug output; `None`
    /// costs nothing and never touches the merged image.
    ///
    /// See [`write_election_map`] for the grid and the index convention.
    pub index_map: Option<PathBuf>,
    /// Also write the **n_eff map**: the per-pixel count of frames averaged
    /// into that pixel, as a single-channel 16-bit TIFF. Debug output; `None`
    /// costs nothing and never touches the merged image.
    ///
    /// See [`write_n_eff_map`] for the grid and the value convention.
    pub n_eff_map: Option<PathBuf>,
    /// Also write the **confidence map**: folded rank centrality of the merged
    /// green-luma value among aligned observations, stored from 0 to 1000.
    /// This is observation balance, not calibrated confidence or image quality.
    /// Debug output; `None` costs nothing and never touches
    /// the merged image, but unlike the two maps above it is not free — it
    /// costs a second decode and warp of every frame.
    ///
    /// PYRAMID BACKEND ONLY, which is the point: `--n-eff-map` and
    /// `--index-map` are both refused there, so before this the default merge
    /// emitted an image and no per-pixel evidence of any kind.
    ///
    /// See [`write_confidence_map`] for the grid, value convention and limits.
    pub confidence_map: Option<PathBuf>,
    /// Fit and apply a per-frame affine photometric gain. **Default on**
    /// since V-TONE; it was opt-in from M99 until then.
    ///
    /// M24 measured real per-frame drift that EXIF does not predict — 0.91%
    /// peak-to-peak on `109MSDCF`, 11.70% on `coffee-bean` — so a gated
    /// average without this term is reading an exposure change as a signal
    /// change.
    ///
    /// Three-valued since M125. [`PhotometricMode::Auto`] decides per stack
    /// from that same measured drift. It is **not** the default and should not
    /// be made one: `AUTO_FRAMES_DOMAIN` is `33..=100`, so `auto` abstains
    /// with code U1 on every stack this rig actually shoots (205 and 299
    /// frames), which makes it identical to `Off` in practice.
    ///
    /// M122's KEEP-OFF no longer stands: see [`resolve_photometric_mode`] for
    /// the partition that retired it, and for the two caveats that travel with
    /// it. Also settable via `STREHL_PHOTOMETRIC=off|on|auto`.
    pub photometric: PhotometricMode,
    /// Which channel supplied [`MergeOptions::photometric`] -- flag, env, or the
    /// compiled-in default -- so the run banner can report the mode without
    /// claiming a request that nobody made.
    pub photometric_source: SettingSource,
    /// Solve the ladder for the gate that achieves this mean `n_eff`.
    ///
    /// **This, not `gates`, is the parameter the project intends to ship.**
    /// A fixed threshold is not a calibration. M52 re-measured this across all
    /// seven stacks against the current pipeline: at gate 2.0 mean `n_eff` runs
    /// **1.177 (`foam`) to 14.386 (`coffee-bean`), a 12.22x spread**, and the
    /// gate needed to reach `n_eff = 3` runs **0.7618 to 21.9934, a factor of
    /// 28.9**. `foam` cannot reach `n_eff = 3` anywhere on the shipped 0.5-4.0
    /// ladder. A target `n_eff` transfers where a gate does not, and it is the
    /// quantity fact 212 calibrated.
    ///
    /// Fact 324 published "2.26 to 7.42" and "1.1 to 2.9" from a five-stack
    /// sweep taken before commit `2a4f5c5` corrected the ISO-50 gain floor. Its
    /// conclusion held and its magnitude was understated by 3.7x. The numbers
    /// above are M52's (`docs/research/M52-gate-cluster-verified.md`), whose
    /// independent Python merge agrees with the shipped binary to <= 0.09% on
    /// all seven stacks.
    pub target_n_eff: Option<f64>,
    /// Gather per-pixel through-focus sufficient statistics during pass two.
    ///
    /// Opt-in because it is not free, and **two different per-worker figures
    /// are in circulation for it**, so this says which is which:
    ///
    /// * **60 B/px = 494 MB** is [`ThroughFocus`] *alone*, the payload of the
    ///   struct itself. It is the right number for "what does the gathered
    ///   statistic cost", and the wrong one for "what does this flag cost".
    /// * **64 B/px = 527 MB** is what setting this field actually costs, and
    ///   is what a run reports, because it also forces a `FINE_FIELD_PER_PX`
    ///   4 B/px fine focus plane into every pass-two worker. This is the
    ///   number a user deciding whether to pass `--stats` wants.
    ///
    /// Neither is stale; they are two quantities under one label, which is the
    /// failure mode section 5 of `SYNTHESIS.md` calls the corpus's worst. The
    /// 527 figure is `px * (FINE_FIELD_PER_PX + gathers * bytes_per_pixel())`
    /// at `gathers = 1`; `stats_placebo` raises `gathers` to 2 and the total
    /// to 124 B/px, so 527 MB is the floor for this flag, not a constant.
    ///
    /// Either way it reduces the worker count the memory budget licenses. With
    /// it off, the merge path's memory is exactly what M37/M38 measured.
    pub stats: bool,
    /// Also gather a frame-permutation placebo alongside the statistics.
    ///
    /// Doubles the statistics memory. Without it the bimodality channel has no
    /// null on this stack and its absolute value means nothing.
    pub stats_placebo: bool,
    /// Tail fraction per channel for the "do not trust" union mask. M34 used
    /// 0.05 and measured a 14.278% union.
    pub confidence_tail: f64,
    /// Interpolator each frame is gathered with when the merge registers.
    ///
    /// **Default [`align_cmd::DEFAULT_RESAMPLER_NAME`], which is the literal
    /// `merge_config` used to return**, so a merge that does not pass
    /// `--resampler` is byte-identical to every merge rendered before this
    /// field existed. Whether the default should move is pre-registered in
    /// `docs/research/ORCH-kernel-decision.md` and is not this field's decision.
    ///
    /// `clamped-catmull` is an opt-in nonlinear limiter. Its scalar hull
    /// guarantee is not a spatial-fidelity result, and restoration is refused
    /// for it because the restoration model requires a linear kernel.
    ///
    /// It reaches pixels only through the **solve** path: with
    /// [`WARPMAP_ENV`] set the named sidecar carries its own resampler and wins,
    /// which [`alignment_for`] says out loud rather than silently ignoring the
    /// flag.
    pub resampler: Resampler,
    /// Which merge actually produces the pixels.
    ///
    /// Resolved in `main.rs` from `--merge` / [`MERGE_BACKEND_ENV`] so that an
    /// unrecognised spelling is one error in one place, exactly as
    /// [`resolve_photometric_mode`] does it.
    pub backend: MergeBackend,
    /// What to do about the region only *some* frames cover: shrink the field
    /// of view and upsample (the default), or emit the covered rectangle at
    /// unity scale. See [`align_cmd::CoverMode`].
    ///
    /// Resolved in `main.rs` from `--cover` / [`align_cmd::COVER_ENV`] so that
    /// an unrecognised spelling is one error in one place, and carried here
    /// rather than read from the environment at each of the two call sites --
    /// which is what keeps **both** backends on the same decision. A previous
    /// fix in this file reached one backend and shipped broken in the other.
    pub cover: align_cmd::CoverMode,
    /// Which channel chose [`MergeOptions::cover`], for the banner.
    pub cover_source: SettingSource,
    /// Configuration for [`MergeBackend::Pyramid`]. Ignored, and REFUSED by
    /// `main.rs` rather than ignored silently, under the other backend.
    pub pyramid: MergeConfig,
}

/// Which merge produces the merged pixels.
///
/// Two merges exist in this tree and until now only one of them was reachable
/// from the binary. The Laplacian multi-band merge lived in
/// `crates/strehl-cli/examples/blend-render.rs`, which ships nothing, and is
/// what every good render in the research corpus was made with. This enum is
/// what connects it to `strehl stack`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MergeBackend {
    /// [`strehl_core::pyramid`]: a Laplacian multi-band merge.
    ///
    /// Selection happens per band and per coefficient rather than per pixel, so
    /// a depth boundary is a transition in each band's own frequency rather
    /// than a step in the image, and the coarse bands -- where the eye reads
    /// the "cut-out sticker" rim -- stay gently blended while the fine bands,
    /// where acuity lives, run near winner-take-all.
    ///
    /// Reachable, and **the default**. See [`DEFAULT_MERGE_BACKEND`].
    Pyramid,
    /// [`strehl_core::merge`]: the regularised-winner, noise-gated estimator.
    ///
    /// **What shipped before this flag existed**, and what the older quality
    /// numbers in the corpus were measured on. `--merge estimator` is
    /// byte-identical to what `strehl stack` did before the backend switch
    /// existed, which is why every row in `tests/byte-freeze.rs` names it.
    Estimator,
}

/// The backend `strehl stack` runs when neither `--merge` nor `STREHL_MERGE`
/// names one.
///
/// # This constant is the flip
///
/// Changing it to [`MergeBackend::Pyramid`] moves the shipped merge. It is a
/// named constant rather than a `#[default]` attribute precisely so that the
/// decision has one address and a reviewer can see the whole of it at once.
///
/// It is one line in the source and it is not one line in effect, and the
/// difference is worth stating before someone flips it in a hurry. Both arms
/// are wired, both are reachable, both share one develop path, and the flag,
/// its env twin and the cross-backend refusals are all written against
/// whichever value sits here, so no shipped test breaks -- `tests/byte-freeze.rs`
/// is immune because `Freeze::argv` passes `--merge estimator` explicitly.
/// But eight flags are estimator-only and `main.rs` REFUSES them under
/// `--merge pyramid` rather than ignoring them, so every invocation that
/// passes one without also naming the backend starts failing. Swept over this
/// repository that is 338 call sites in 185 files, of which 189 are executable
/// (144 `.ps1`, 42 `.py`, 3 `.rs`); `--gate` alone accounts for 275. Those
/// failures are loud rather than silent, which is the design, but they are not
/// nothing, and a harness that dies is a measurement that does not happen.
///
/// Prose that moves with this line: the `(DEFAULT)` marker and the "NOT the
/// default yet" paragraph in `main.rs`'s `Stack` help, `--merge`'s own "(the
/// default)", the variant docs above, the two runtime banners at the head of
/// each merge (via [`merge_banner`]), and `scripts/check-defaults.py`'s
/// `STREHL_MERGE` registry entry. All but the last are covered by tests that
/// compare the rendered string against this constant, so flipping the value
/// fails the suite until the words follow. That coupling is deliberate: this
/// project has already shipped a subject line asserting a default that the code
/// did not have, and a stale `(DEFAULT)` in `--help` is the same defect where
/// more people would read it.
///
/// The banners were missing from that list until a binary built with this
/// constant flipped was actually run. It printed `(--merge pyramid; reachable,
/// NOT the default)` while running as the default. Reading the enumeration back
/// would not have caught it, because the enumeration was the thing that was
/// wrong; only executing the flipped build did.
///
/// # Why it is the pyramid
///
/// Because the criterion this line was written against was met, and then the
/// picture agreed with it.
///
/// The condition recorded here was: *"This line moves when a pyramid arm
/// measured at its own default gate passes the acceptance gate -- not on the
/// halo alone, and not on numbers borrowed from a gate the default does not
/// use."* Both halves of that are now satisfied, and the table below is the
/// arm a flip actually ships: stock `MergeConfig::default()`, band gate 2.00,
/// no `--pyramid-gate` anywhere. Measured through ONE binary, both arms
/// camera-linear with `--demosaic`, `STREHL_FIX_CA` and `STREHL_PHOTOMETRIC`
/// explicitly unset, so the arms differ in the merge and nothing else:
///
/// | subject | arm | clip% | acuity | microC | p1 |
/// | --- | --- | --- | --- | --- | --- |
/// | couch-fibers | estimator | 0.0000 | 334.1 | 289.88 | 3068 |
/// | | pyramid | 0.0000 | **373.2** | **339.73** | 3232 |
/// | flower-bud-alone | estimator | 0.0001 | 126.9 | 54.21 | 1028 |
/// | | pyramid | **0.0000** | **223.4** | **117.55** | **1042** |
/// | lavendar | estimator | 0.0000 | 165.9 | 42.83 | 1939 |
/// | | pyramid | 0.0000 | **330.4** | **161.58** | 2462 |
///
/// Those are this render's own numbers, not the ones this doc block used to
/// carry. The earlier table quoted couch-fibers at 290.3/274.76 for the
/// estimator; that was a different render at a band gate this command does not
/// ship, and the reference arm moved with it. Comparing a new treatment against
/// an old control is how a corpus drifts without anyone deciding to move it.
///
/// The clip that blocked this line is gone: **1.4043% -> 0.0000%**, and `p1`
/// no longer collapses (1042 against the estimator's 1028, where it used to
/// read 334). Both were one finding about the black point rather than two --
/// `accept.py`'s clip predicate is `np.any(im == 0, axis=2)`, black only -- and
/// `Hull::InputRange` in `pyramid.rs` addressed it at the source by confining
/// the reconstruction to the hull of its own inputs.
///
/// The second blocker recorded here was that every number on this page had
/// been taken at `--pyramid-gate 4`, a configuration `strehl stack` does not
/// ship. That is no longer true of anything above.
///
/// # The halo, in absolute DN rather than in a ratio
///
/// The owner's standing complaint is a hard white halo tracing the silhouette
/// on dark-subject, bright-ground stacks, and a broad dark aura outside it.
/// Scored through ONE mask and ONE distance transform taken from the estimator
/// arm, so both columns read an identical pixel population
/// (`experiments/BUILD-BLEND/dnlevel.py`):
///
/// | subject | zone | estimator | pyramid |
/// | --- | --- | --- | --- |
/// | flower-bud-alone | aura d=80-200 px, vs own far field | -4739 DN | **-166 DN** |
/// | coffee-bean | aura d=80-200 px, vs own far field | -5629 DN | **-1765 DN** |
///
/// Levels, not errors, and deliberately so. An upper-envelope estimator was
/// measured on this project to carry a **+0.845 sigma bias, upward**, against a
/// defect that is a *darkening*; at sigma_frame ~ 200 DN that is +169 DN, and
/// an estimator with it nulls a veiling error metric arithmetically without
/// improving the photograph. The discriminator is the far field, where no aura
/// reaches: the pyramid's far field is **-113 DN** on flower-bud and **-317
/// DN** on coffee-bean, i.e. very slightly DARKER, while the near-silhouette
/// rows move **+4452 DN** and **+6965 DN**. A bias faking the fix moves both
/// the same way; this moves them in opposite directions, with the local change
/// 14-22x the global one.
///
/// The placebo agrees. `109MSDCF` has no depth separation and therefore no
/// silhouette to blend across, so a merge change should do nothing to it. It
/// does nothing to it: median **+0 DN**, mean **+5 DN**, worst 6x6 tile
/// **32 DN**, against the +4452 DN it moves on a subject that does have a
/// boundary.
///
/// # What is NOT fixed, recorded here because it ships too
///
/// `accept.py` still reads FAIL on `coffee-bean`, on micro-contrast, at 67.2%
/// of the estimator. Two things are true about that number and neither is an
/// excuse. It is inflated: `microC` is a median local standard deviation, the
/// estimator's dark regions carry a blotchy mottle the pyramid does not, and
/// at 1:1 there is no visible detail loss. It is also not empty: `coffee-bean`
/// is the only subject whose interior standard deviation falls, and the only
/// one where the pyramid more than doubles white-rail clipping, 1.17% ->
/// 2.86%. That is the highlight-side twin of the black-point collapse fixed
/// above -- where the inputs reach the rail, the hull permits the rail -- and
/// it is BUILD-BLEND's to fix in `pyramid.rs`.
///
/// The band gate is also not gating where it claims to. `pyramid.rs`'s own
/// `averaged` diagnostic reads `49.1% 0.0% 0.0% 0.0% 0.0% 0.0% 0.0%`: it gates
/// at level 0 and not at all at levels 1-6, because the per-band floor is
/// derived by pushing WHITE noise through the operators while real
/// post-demosaic noise is spatially correlated and carries more coarse-scale
/// energy than that predicts. Backdrop noise is up 1.14-3.87x as a result.
///
/// The flip happens anyway, and the reason is a judgement about which defect
/// disqualifies a print. A merge that renders a subject's edge properly and
/// clips 1.4% of the frame is not better than one that smears the edge; that
/// was the old reasoning and it was right, which is why this line did not move
/// until the clip was fixed. A merge that renders the edge properly and is
/// noisier in one subject's backdrop IS better than one that draws a cut-out
/// sticker rim around every subject with an occlusion boundary, because the
/// rim disqualifies the frame and the noise does not.
pub const DEFAULT_MERGE_BACKEND: MergeBackend = MergeBackend::Pyramid;

impl Default for MergeBackend {
    fn default() -> Self {
        DEFAULT_MERGE_BACKEND
    }
}

impl MergeBackend {
    /// Parse a backend name. **An unrecognised value is an error**, in either
    /// channel, for the same reason `--photometric` refuses one: a merge that
    /// silently fell back to the other merge is indistinguishable, from the
    /// terminal, from one that did what was asked.
    pub fn parse(v: &str) -> Result<Self> {
        match v.trim().to_ascii_lowercase().as_str() {
            "pyramid" | "bands" | "blend" => Ok(Self::Pyramid),
            "estimator" | "merge" | "legacy" => Ok(Self::Estimator),
            other => bail!(
                "unknown merge backend {other:?}; valid values are `estimator` (the default, the \
                 regularised-winner noise-gated merge) and `pyramid` (the Laplacian multi-band \
                 merge)"
            ),
        }
    }

    /// The spelling `--merge` accepts for this backend, and the one the
    /// refusal messages quote back, so a message can never name a value the
    /// parser would reject.
    pub fn name(self) -> &'static str {
        match self {
            Self::Pyramid => "pyramid",
            Self::Estimator => "estimator",
        }
    }

    /// The other backend. Used to name the one a refused flag belongs to.
    pub fn other(self) -> Self {
        match self {
            Self::Pyramid => Self::Estimator,
            Self::Estimator => Self::Pyramid,
        }
    }
}

/// The banner line a merge prints before it runs, with the default claim
/// supplied rather than assumed.
///
/// Split from [`merge_banner`] so that all four strings are reachable from a
/// test without mutating [`DEFAULT_MERGE_BACKEND`]. A test that skipped the
/// branch the constant does not currently select would report a pass for a
/// string nobody had looked at.
fn merge_banner_for(backend: MergeBackend, is_default: bool) -> &'static str {
    match (backend, is_default) {
        (MergeBackend::Estimator, true) => {
            "strehl stack -- regularised winner + noise-gated average (THE DEFAULT PATH, an estimator)"
        }
        (MergeBackend::Estimator, false) => {
            "strehl stack -- regularised winner + noise-gated average (--merge estimator; reachable, NOT the default)"
        }
        (MergeBackend::Pyramid, true) => {
            "strehl stack -- LAPLACIAN MULTI-BAND MERGE (--merge pyramid; THE DEFAULT PATH)"
        }
        (MergeBackend::Pyramid, false) => {
            "strehl stack -- LAPLACIAN MULTI-BAND MERGE (--merge pyramid; reachable, NOT the default)"
        }
    }
}

/// The banner line for `backend`, with its default claim derived from
/// [`DEFAULT_MERGE_BACKEND`].
///
/// Both banners used to state their role as a literal. That was measured to be
/// wrong: a binary built with the constant flipped to `Pyramid` printed
/// `(--merge pyramid; reachable, NOT the default)` while running as the
/// default, and the estimator's line went on claiming `THE DEFAULT PATH` after
/// it had stopped being one. The `--help` strings are covered by tests in
/// `main.rs`; these two were not, and they are the copy a user actually sees
/// on every run, so they were the worst of the set to leave hardcoded.
pub fn merge_banner(backend: MergeBackend) -> &'static str {
    merge_banner_for(backend, backend == DEFAULT_MERGE_BACKEND)
}

/// Env-var twin of `--merge`, for A/B harnesses that cannot edit argv.
pub const MERGE_BACKEND_ENV: &str = "STREHL_MERGE";

/// Where the merge backend came from, for the run log and for tests.
///
/// The distinction that matters is `Flag`/`Env` (the user STATED a backend)
/// against `Inferred`/`Default` (they did not). Contradicting flags are refused
/// only in the first case, because only there is there a contradiction: if the
/// user never named a backend, a lone `--gate` is not a disagreement with
/// anything, it is the only thing they said about which merge they want.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum MergeSource {
    /// `--merge` on the command line.
    Flag,
    /// [`MERGE_BACKEND_ENV`].
    Env,
    /// Deduced from the flag family the caller used.
    Inferred,
    /// Nobody said anything: [`DEFAULT_MERGE_BACKEND`].
    Default,
}

/// The backend the user STATED and where they stated it, or `None` for neither.
///
/// Split out of the choice so that inference can ask "did they say?" without
/// having to ask "what is the default?" in the same breath -- those are
/// different questions, and conflating them is what made a lone
/// `--pyramid-gate` fail against a backend the caller never chose.
///
/// Precedence: `--merge` wins, then [`MERGE_BACKEND_ENV`]. **Neither channel
/// may mean a backend by accident** -- an unrecognised spelling is an error and
/// not a silent fall back, because the whole point of this switch is that which
/// merge ran must be knowable.
///
/// The environment is parsed on EVERY call, including the calls the flag wins.
/// The obvious implementation returns on the flag before it ever looks at the
/// environment, and then `STREHL_MERGE=banana` is ignored for exactly as long
/// as argv happens to carry `--merge` -- so the same environment is an error on
/// one command line and silent on the next, and which one you get depends on an
/// unrelated argument. VERIFY-WIRE found that as F5 and measured it:
/// `STREHL_MERGE=banana --merge estimator` exited 0. The flag still WINS. It
/// just no longer excuses a malformed environment.
///
/// Empty, whitespace-only and non-UTF-8 values are NOT errors: they mean the
/// variable carries no opinion, which is what an exported-but-cleared variable
/// means in every shell. That asymmetry is this function's, not the parser's --
/// `MergeBackend::parse` refuses those spellings, and a test pins which of the
/// two owns the decision.
///
/// NOTE: [`resolve_photometric_mode`] still has the F5 hole this function no
/// longer has. It is deliberately not fixed in the same change:
/// `STREHL_PHOTOMETRIC` is in live use by another agent's measurements tonight,
/// and widening its error surface mid-run would invalidate them. The divergence
/// is recorded here so it is not mistaken for an oversight.
pub fn stated_merge_backend(flag: Option<&str>) -> Result<Option<(MergeBackend, MergeSource)>> {
    let from_env = match std::env::var(MERGE_BACKEND_ENV) {
        Ok(v) if !v.trim().is_empty() => Some(
            MergeBackend::parse(&v)
                .with_context(|| format!("reading {MERGE_BACKEND_ENV}={v:?}"))?,
        ),
        _ => None,
    };
    if let Some(v) = flag {
        let backend = MergeBackend::parse(v).with_context(|| format!("reading --merge {v:?}"))?;
        return Ok(Some((backend, MergeSource::Flag)));
    }
    Ok(from_env.map(|b| (b, MergeSource::Env)))
}

/// A resolved backend, with the sentence the run log prints to say why.
#[derive(Debug)]
pub struct MergeChoice {
    pub backend: MergeBackend,
    pub source: MergeSource,
    /// Ready to print, e.g. `estimator (inferred from --gate; pass --merge
    /// pyramid to override)`.
    pub why: String,
}

/// Choose the merge backend, inferring it from the flag families when -- and
/// only when -- the caller did not state one.
///
/// This is the single entry point `strehl stack` uses. There is deliberately no
/// no-inference twin: a second public resolver that nothing calls would be an
/// unreachable function in the one file whose entire subject is reachability.
/// Callers wanting the stated-only answer ask [`stated_merge_backend`], which
/// this is built from and which returns `None` rather than inventing a default.
///
/// The rules, in order:
///
/// * stated (`--merge`, then [`MERGE_BACKEND_ENV`]) wins outright, and the
///   caller's contradicting flags are refused exactly as before;
/// * otherwise one family given, that family's backend;
/// * otherwise both families given, a hard error -- genuinely ambiguous, and
///   guessing here would be the silent choice this whole switch exists to
///   prevent;
/// * otherwise [`DEFAULT_MERGE_BACKEND`].
///
/// **This does not weaken the refusal.** The refusal exists so that a flag
/// which parses, prints nothing and does nothing cannot be mistaken for one
/// that works. Under inference the flag does precisely what it always did, on
/// the backend that implements it, and whenever the user names a backend a
/// contradicting flag is still refused with the same message. What changes is
/// the false-positive rate: a lone `--pyramid-gate` used to fail against a
/// default the caller never asked for.
///
/// `STREHL_MERGE` counts as STATED, deliberately. Were it not to count, then
/// `STREHL_MERGE=pyramid` alongside `--gate` would infer the estimator and
/// ignore the variable entirely -- an environment setting that parses, prints
/// nothing and does nothing, which is the exact failure this module refuses to
/// ship. Setting it is a deliberate act and it is treated as one.
pub fn choose_merge_backend(
    flag: Option<&str>,
    estimator_flags: &[&str],
    pyramid_flags: &[&str],
) -> Result<MergeChoice> {
    if let Some((backend, source)) = stated_merge_backend(flag)? {
        let why = match source {
            MergeSource::Flag => format!("{} (--merge)", backend.name()),
            _ => format!("{} ({MERGE_BACKEND_ENV})", backend.name()),
        };
        return Ok(MergeChoice {
            backend,
            source,
            why,
        });
    }
    let infer = |backend: MergeBackend, from: &[&str]| MergeChoice {
        backend,
        source: MergeSource::Inferred,
        why: format!(
            "{} (inferred from {}; pass --merge {} to override)",
            backend.name(),
            from.join(", "),
            backend.other().name()
        ),
    };
    match (estimator_flags.is_empty(), pyramid_flags.is_empty()) {
        (true, true) => Ok(MergeChoice {
            backend: DEFAULT_MERGE_BACKEND,
            source: MergeSource::Default,
            why: format!("{} (default)", DEFAULT_MERGE_BACKEND.name()),
        }),
        (false, true) => Ok(infer(MergeBackend::Estimator, estimator_flags)),
        (true, false) => Ok(infer(MergeBackend::Pyramid, pyramid_flags)),
        (false, false) => bail!(
            "{} names the estimator merge and {} names the pyramid, but no --merge was given, \
             so there is nothing to arbitrate between them. Pass --merge estimator or \
             --merge pyramid to say which you meant. This is refused rather than guessed \
             because a merge chosen by tie-break is a merge nobody chose.",
            estimator_flags.join(", "),
            pyramid_flags.join(", "),
        ),
    }
}

/// Parse `--pyramid-select`. Unknown spellings are errors, not defaults.
pub fn parse_select_mode(v: &str) -> Result<SelectMode> {
    match v.trim().to_ascii_lowercase().as_str() {
        "soft" | "soft-power" | "softpower" => Ok(SelectMode::SoftPower),
        "hard" | "hard-max" | "hardmax" | "pmax" => Ok(SelectMode::HardMax),
        other => {
            bail!("unknown --pyramid-select {other:?}; valid values are `soft` and `hard-max`")
        }
    }
}

/// Parse `--pyramid-base`. Unknown spellings are errors, not defaults.
pub fn parse_base_band(v: &str) -> Result<BaseBand> {
    match v.trim().to_ascii_lowercase().as_str() {
        "mean" => Ok(BaseBand::Mean),
        "weighted" | "weighted-from-coarsest" => Ok(BaseBand::WeightedFromCoarsest),
        other => bail!("unknown --pyramid-base {other:?}; valid values are `mean` and `weighted`"),
    }
}

/// The outcome of solving a measured gate ladder for a target mean `n_eff`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(crate) enum Solve {
    /// The target lies inside the ladder; this gate reaches it.
    Gate(f64),
    /// The target is below everything the ladder measured. The reported gate is
    /// the ladder's lowest, and it already averages more than asked.
    BelowLadder { lowest_gate: f64, lowest: f64 },
    /// The target is above everything the ladder measured. Extrapolating a gate
    /// from a ladder that never reached the target would be inventing a number.
    AboveLadder { highest_gate: f64, highest: f64 },
    /// The ladder is not usable — fewer than two points, or not monotone.
    Unusable(&'static str),
}

/// Solve a measured `(gate, mean n_eff)` ladder for the gate hitting `target`.
///
/// # Why interpolation and not bisection
///
/// Pass two folds every gate in the ladder into its own accumulator for the
/// price of one decode, so a ladder is nearly free while each bisection step
/// costs a whole pass. One sweep therefore *is* the solve.
///
/// # Why log-log
///
/// The ladder is geometric in the gate and `n_eff` grows superlinearly in it
/// (109MSDCF: 1.414, 1.884, 2.891, 4.987 at gates 0.5, 1, 2, 4). Linear
/// interpolation on those points would systematically overestimate the gate.
/// In log-log the same ladder is close to straight, so the residual curvature
/// between adjacent rungs is small.
///
/// # Monotonicity is checked, not assumed
///
/// Admission is a threshold on a field fixed before the gate is applied, so a
/// larger gate admits a superset and `n_eff` cannot fall. That makes
/// non-monotonicity a bug rather than a property of the data, and it is
/// reported as `Unusable` rather than silently interpolated across.
pub(crate) fn solve_gate_for_n_eff(ladder: &[(f64, f64)], target: f64) -> Solve {
    if ladder.len() < 2 {
        return Solve::Unusable("a ladder needs at least two rungs to interpolate");
    }
    if target.is_nan() || target <= 1.0 {
        return Solve::Unusable("a target n_eff must exceed 1.0; the winner is always admitted");
    }
    let mut v: Vec<(f64, f64)> = ladder.to_vec();
    v.sort_by(|a, b| {
        a.0.partial_cmp(&b.0)
            .expect("gate ladder must not hold NaN")
    });
    if v.windows(2).any(|w| w[1].1 < w[0].1) {
        return Solve::Unusable("n_eff fell as the gate rose, which is a bug, not a measurement");
    }
    if v.iter().any(|r| r.0 <= 0.0 || r.1 <= 0.0) {
        return Solve::Unusable("log-log interpolation needs strictly positive rungs");
    }

    let (lo, hi) = (v[0], v[v.len() - 1]);
    if target < lo.1 {
        return Solve::BelowLadder {
            lowest_gate: lo.0,
            lowest: lo.1,
        };
    }
    if target > hi.1 {
        return Solve::AboveLadder {
            highest_gate: hi.0,
            highest: hi.1,
        };
    }
    for w in v.windows(2) {
        let ((g0, n0), (g1, n1)) = (w[0], w[1]);
        if target >= n0 && target <= n1 {
            if (n1 - n0).abs() < f64::EPSILON {
                return Solve::Gate(g0);
            }
            let f = (target.ln() - n0.ln()) / (n1.ln() - n0.ln());
            return Solve::Gate((g0.ln() + f * (g1.ln() - g0.ln())).exp());
        }
    }
    Solve::Unusable("the target fell between no pair of rungs, which cannot happen")
}

/// Report the solve, or explain why the sweep did not answer the question.
fn report_target_solve(est: &[Estimator], target: Option<f64>) {
    let Some(target) = target else {
        eprintln!(
            "gate solve      : not requested. Pass --target-n-eff 3 to solve the ladder for a\n\
             \x20                 gate, which is what fact 324 says you should be setting."
        );
        eprintln!();
        return;
    };
    let ladder: Vec<(f64, f64)> = est
        .iter()
        .map(|e| (e.gate().threshold as f64, e.mean_n_eff()))
        .filter(|r| r.0 > 0.0)
        .collect();

    eprintln!("--- gate solved for a target n_eff (MEASURED ladder, INTERPOLATED gate) ---");
    match solve_gate_for_n_eff(&ladder, target) {
        Solve::Gate(g) => {
            eprintln!("target n_eff    : {target:.3}");
            eprintln!("gate            : {g:.4}   (log-log interpolation between measured rungs)");
            eprintln!(
                "                  Re-run with --gate {g:.4} to confirm; interpolation is not\n\
                 \x20                 a measurement, and the rungs bracketing it are."
            );
        }
        Solve::BelowLadder {
            lowest_gate,
            lowest,
        } => eprintln!(
            "target n_eff {target:.3} is below the ladder: gate {lowest_gate:.4} already \
             averages {lowest:.3}.\n                  Extend the ladder downward to solve it."
        ),
        Solve::AboveLadder {
            highest_gate,
            highest,
        } => eprintln!(
            "target n_eff {target:.3} is above the ladder: gate {highest_gate:.4} reaches only \
             {highest:.3}.\n                  Extend the ladder upward; extrapolating would be \
             inventing a number."
        ),
        Solve::Unusable(why) => eprintln!("cannot solve    : {why}"),
    }
    eprintln!();
}

///
/// # Why more than one number
///
/// **`m2_pooled_abs` is fact 24's convention**, identified by measurement, not
/// by assumption: M2's harness is not preserved in the repository, so M38 §1
/// computed seven candidate conventions with an independent numpy
/// implementation and asked which reproduced the published 11.89 and 18.58.
/// `mean(0.5*(|dx| + |dy|))` hits both to **0.01% and 0.02%**. The pre-registered
/// guess — single-axis `|dx|`, predicted from the pi/2 ratio between an
/// isotropic magnitude and one component — matched one ROI and missed the other
/// by 17.5%, because ROI `64,800` is **1.43x anisotropic** (`|dy|` 21.84 against
/// `|dx|` 15.32). Reporting this column is what makes any comparison against
/// fact 24 legitimate; the two harnesses differ by 1.55x and 1.60x, an
/// ROI-dependent factor, so the conversion cannot be a constant.
///
/// # Why the correction exists
///
/// **Mean |grad| is confounded by noise, and the confound has the same sign as
/// the effect the metric is used to detect.** Noise contributes gradient. A
/// merge that reduces sigma therefore reduces mean |grad| *even with zero
/// blur*, so an uncorrected reading charges the merge for the very thing it is
/// supposed to do. This is not hypothetical here: M2 measured that argmax
/// *raises* gradient (fact 24), and argmax also raises noise (fact 19) — the
/// same confound, read as a virtue.
///
/// The squared form is additively decomposable where the absolute form is not:
/// `E[dx^2] = E[dx_signal^2] + E[dx_noise^2]`. With forward differences and
/// per-pixel `sigma`, the noise contribution at pixel `i` is exactly
/// `2*sigma_i^2 + sigma_{i+1}^2 + sigma_{i+w}^2`, so
/// `corrected_rms = sqrt(max(0, raw_rms^2 - noise_rms^2))` removes it using the
/// calibrated model rather than an assumption. M77 showed why that subtraction
/// is insufficient after selection: model sigma does not include max-over-N
/// inflation. Invariant 2 now uses [`cross_fitted_detail`]; this field remains
/// for component tests and historical columns only.
#[cfg_attr(not(test), allow(dead_code))]
struct DetailMetrics {
    /// `mean(0.5*(|dx| + |dy|))` — fact 24's convention, for comparability.
    m2_pooled_abs: f64,
    /// `mean(hypot(dx, dy))` — isotropic, rotation-invariant.
    iso_mean: f64,
    /// `sqrt(mean(dx^2 + dy^2))` — signal and noise together.
    raw_rms: f64,
    /// The model's prediction for what the noise alone contributes to it.
    noise_rms: f64,
    /// Model-only correction, not the post-selection acceptance headline.
    corrected_rms: f64,
}

/// Compute [`DetailMetrics`] from co-located values and per-pixel predicted
/// sigmas.
///
/// `sigma[i]` must be the predicted standard deviation of `v[i]` in the same
/// units, which for the merged image means it already carries the `1/sqrt(n)`
/// from averaging.
fn detail_metrics(v: &[f32], sigma: &[f32], w: usize, h: usize) -> DetailMetrics {
    if w < 2 || h < 2 {
        return DetailMetrics {
            m2_pooled_abs: 0.0,
            iso_mean: 0.0,
            raw_rms: 0.0,
            noise_rms: 0.0,
            corrected_rms: 0.0,
        };
    }
    let (mut pooled, mut iso, mut sq, mut nsq) = (0.0f64, 0.0f64, 0.0f64, 0.0f64);
    let mut n = 0usize;
    for y in 0..h - 1 {
        for x in 0..w - 1 {
            let i = y * w + x;
            let dx = (v[i + 1] - v[i]) as f64;
            let dy = (v[i + w] - v[i]) as f64;
            pooled += 0.5 * (dx.abs() + dy.abs());
            iso += (dx * dx + dy * dy).sqrt();
            sq += dx * dx + dy * dy;
            let (s0, s1, sw) = (sigma[i] as f64, sigma[i + 1] as f64, sigma[i + w] as f64);
            nsq += 2.0 * s0 * s0 + s1 * s1 + sw * sw;
            n += 1;
        }
    }
    let n = n as f64;
    let raw_rms = (sq / n).sqrt();
    let noise_rms = (nsq / n).sqrt();
    DetailMetrics {
        m2_pooled_abs: pooled / n,
        iso_mean: iso / n,
        raw_rms,
        noise_rms,
        corrected_rms: (raw_rms * raw_rms - noise_rms * noise_rms).max(0.0).sqrt(),
    }
}

#[derive(Clone, Copy, Debug)]
struct GradientPower {
    raw_sum: f64,
    noise_sum: f64,
    noise_covariance_square_sum: f64,
    samples: usize,
}

#[derive(Clone, Copy)]
struct GradientRoi<'a> {
    values: &'a [f32],
    sigma: &'a [f32],
    width: usize,
    height: usize,
}

impl<'a> GradientRoi<'a> {
    fn new(values: &'a [f32], sigma: &'a [f32], width: usize, height: usize) -> Self {
        Self {
            values,
            sigma,
            width,
            height,
        }
    }
}

fn gradient_power_columns(
    v: &[f32],
    sigma: &[f32],
    w: usize,
    h: usize,
    x0: usize,
    x1: usize,
) -> GradientPower {
    assert_eq!(v.len(), w * h);
    assert_eq!(sigma.len(), w * h);
    assert!(x0 < x1 && x1 <= w);
    let (mut raw_sum, mut noise_sum, mut noise_covariance_square_sum, mut samples) =
        (0.0f64, 0.0f64, 0.0f64, 0usize);
    if h < 2 || x1 - x0 < 2 {
        return GradientPower {
            raw_sum,
            noise_sum,
            noise_covariance_square_sum,
            samples,
        };
    }
    let mut gradient_degree = vec![0u8; w * h];
    for y in 0..h - 1 {
        for x in x0..x1 - 1 {
            let i = y * w + x;
            let dx = f64::from(v[i + 1] - v[i]);
            let dy = f64::from(v[i + w] - v[i]);
            raw_sum += dx * dx + dy * dy;
            let (v0, v1, vw) = (
                f64::from(sigma[i]).powi(2),
                f64::from(sigma[i + 1]).powi(2),
                f64::from(sigma[i + w]).powi(2),
            );
            let (dx_variance, dy_variance) = (v0 + v1, v0 + vw);
            noise_sum += dx_variance + dy_variance;
            noise_covariance_square_sum += dx_variance.powi(2) + dy_variance.powi(2);
            gradient_degree[i] += 2;
            gradient_degree[i + 1] += 1;
            gradient_degree[i + w] += 1;
            samples += 1;
        }
    }
    for y in 0..h {
        for x in x0..x1 {
            let i = y * w + x;
            let degree = f64::from(gradient_degree[i]);
            if degree >= 2.0 {
                let variance = f64::from(sigma[i]).powi(2);
                noise_covariance_square_sum += degree * (degree - 1.0) * variance.powi(2);
            }
        }
    }
    GradientPower {
        raw_sum,
        noise_sum,
        noise_covariance_square_sum,
        samples,
    }
}

#[derive(Clone, Copy, Debug)]
struct ControlledDetail {
    raw_power: f64,
    controlled_noise_power: f64,
    signal_power: f64,
    signal_standard_error: f64,
    structure: f64,
    inflation_left: f64,
    inflation_right: f64,
}

/// Remove selection-conditioned gradient noise with a contemporaneous flat
/// control rather than a constant transferred between stack lengths.
///
/// The flat and detail regions are split into disjoint left/right sets of
/// gradient anchors. Each detail half is corrected with the scale fitted on the
/// opposite flat half. When the detail ROI is the flat ROI, as in M77's null,
/// no sample is used both to fit and to evaluate its own scale.
fn cross_fitted_detail(detail: GradientRoi<'_>, flat: GradientRoi<'_>) -> Result<ControlledDetail> {
    ensure!(
        detail.width >= 4 && detail.height >= 2 && flat.width >= 4 && flat.height >= 2,
        "the repaired detail invariant needs flat and detail ROIs at least 4x2"
    );
    let flat_mid = flat.width / 2;
    let detail_mid = detail.width / 2;
    let flat_left = gradient_power_columns(
        flat.values,
        flat.sigma,
        flat.width,
        flat.height,
        0,
        flat_mid,
    );
    let flat_right = gradient_power_columns(
        flat.values,
        flat.sigma,
        flat.width,
        flat.height,
        flat_mid,
        flat.width,
    );
    let detail_left = gradient_power_columns(
        detail.values,
        detail.sigma,
        detail.width,
        detail.height,
        0,
        detail_mid,
    );
    let detail_right = gradient_power_columns(
        detail.values,
        detail.sigma,
        detail.width,
        detail.height,
        detail_mid,
        detail.width,
    );
    ensure!(
        flat_left.samples > 0
            && flat_right.samples > 0
            && detail_left.samples > 0
            && detail_right.samples > 0,
        "the repaired detail invariant has no gradient samples in one ROI half"
    );
    ensure!(
        flat_left.noise_sum > 0.0
            && flat_right.noise_sum > 0.0
            && detail_left.noise_sum > 0.0
            && detail_right.noise_sum > 0.0,
        "the calibrated noise model returned zero gradient power"
    );

    let scale_left = flat_left.raw_sum / flat_left.noise_sum;
    let scale_right = flat_right.raw_sum / flat_right.noise_sum;
    let (scale_for_detail_left, scale_for_detail_right) = (scale_right, scale_left); // M80_CROSS_FITTED_SCALES
    let samples = detail_left.samples + detail_right.samples;
    let raw_sum = detail_left.raw_sum + detail_right.raw_sum;
    let controlled_noise_sum = scale_for_detail_left * detail_left.noise_sum
        + scale_for_detail_right * detail_right.noise_sum;
    let signal_variance_sum = 2.0
        * scale_for_detail_left.powi(2)
        * (detail_left.noise_covariance_square_sum
            + detail_left.noise_sum.powi(2) * flat_right.noise_covariance_square_sum
                / flat_right.noise_sum.powi(2))
        + 2.0
            * scale_for_detail_right.powi(2)
            * (detail_right.noise_covariance_square_sum
                + detail_right.noise_sum.powi(2) * flat_left.noise_covariance_square_sum
                    / flat_left.noise_sum.powi(2));
    ensure!(
        scale_left.is_finite()
            && scale_right.is_finite()
            && controlled_noise_sum.is_finite()
            && controlled_noise_sum > 0.0,
        "the flat-control selection-noise scale is not finite and positive"
    );
    ensure!(
        signal_variance_sum.is_finite() && signal_variance_sum > 0.0,
        "the calibrated noise model returned no finite detail-power variance"
    );
    let raw_power = raw_sum / samples as f64;
    let controlled_noise_power = controlled_noise_sum / samples as f64;
    Ok(ControlledDetail {
        raw_power,
        controlled_noise_power,
        signal_power: raw_power - controlled_noise_power,
        signal_standard_error: signal_variance_sum.sqrt() / samples as f64,
        structure: (raw_power / controlled_noise_power).sqrt(),
        inflation_left: scale_left.sqrt(),
        inflation_right: scale_right.sqrt(),
    })
}

const DETAIL_FALSE_ANSWER_RATE: f64 = 0.01;
const DETAIL_DETECTION_Z: f64 = 2.326_347_874;

#[derive(Clone, Copy, Debug, PartialEq)]
enum DetailRetention {
    NotMeasurable,
    Measured(f64),
}

fn detail_target_is_measurable(detail: ControlledDetail) -> bool {
    detail.signal_power > DETAIL_DETECTION_Z * detail.signal_standard_error
}

fn equal_noise_retention(
    candidate: ControlledDetail,
    selector: ControlledDetail,
) -> DetailRetention {
    if !detail_target_is_measurable(selector) {
        return DetailRetention::NotMeasurable;
    }
    if selector.raw_power <= 0.0 {
        return DetailRetention::Measured(f64::NAN);
    }
    DetailRetention::Measured(
        ((candidate.signal_power + selector.controlled_noise_power).max(0.0) / selector.raw_power)
            .sqrt(),
    )
}

/// Merged green over an ROI, black-subtracted, in plane coordinates.
///
/// Deliberately the same shape as [`roi_green`] so the two sides of the detail
/// ratio are gathered the same way.
fn roi_green_merged(est: &Estimator, roi: Roi, geom: PlaneGeometry, black: f32) -> Vec<f32> {
    let mut out = Vec::with_capacity(roi.width * roi.height);
    for py in roi.y..roi.y + roi.height {
        for px in roi.x..roi.x + roi.width {
            out.push(est.green_mean(geom.index(px, py)) - black);
        }
    }
    out
}

struct SelectedRoi {
    roi: Roi,
    values: Vec<f32>,
    seen: Vec<bool>,
}

impl SelectedRoi {
    fn new(roi: Roi) -> Self {
        Self {
            roi,
            values: vec![0.0; roi.width * roi.height],
            seen: vec![false; roi.width * roi.height],
        }
    }

    fn fold(
        &mut self,
        frame: &Frame,
        frame_index: u16,
        best_index: &[u16],
        geom: PlaneGeometry,
        black: f32,
    ) {
        let values = roi_green(frame, self.roi, black);
        for y in 0..self.roi.height {
            for x in 0..self.roi.width {
                let local = y * self.roi.width + x;
                let global = geom.index(self.roi.x + x, self.roi.y + y);
                if best_index[global] == frame_index {
                    assert!(
                        !self.seen[local],
                        "selector ROI pixel {local} was supplied by two frames"
                    );
                    self.values[local] = values[local];
                    self.seen[local] = true;
                }
            }
        }
    }

    fn absorb(&mut self, other: &Self) {
        assert_eq!(self.roi, other.roi);
        for i in 0..self.values.len() {
            if other.seen[i] {
                assert!(
                    !self.seen[i],
                    "selector ROI pixel {i} occurred in two worker chunks"
                );
                self.values[i] = other.values[i];
                self.seen[i] = true;
            }
        }
    }

    fn is_complete(&self) -> bool {
        self.seen.iter().all(|v| *v)
    }
}

struct SelectorRois {
    flat: SelectedRoi,
    detail: SelectedRoi,
}

impl SelectorRois {
    fn new(flat: Roi, detail: Roi) -> Self {
        Self {
            flat: SelectedRoi::new(flat),
            detail: SelectedRoi::new(detail),
        }
    }

    fn fold(
        &mut self,
        frame: &Frame,
        frame_index: u16,
        best_index: &[u16],
        geom: PlaneGeometry,
        black: f32,
    ) {
        self.flat.fold(frame, frame_index, best_index, geom, black);
        self.detail
            .fold(frame, frame_index, best_index, geom, black);
    }

    fn absorb(&mut self, other: &Self) {
        self.flat.absorb(&other.flat);
        self.detail.absorb(&other.detail);
    }

    fn is_complete(&self) -> bool {
        self.flat.is_complete() && self.detail.is_complete()
    }
}

struct Plan {
    workers: usize,
    chunks: usize,
    chunk_len: usize,
    pass1_bytes: usize,
    pass2_bytes: usize,
    stats_bytes: usize,
    roi_bytes: usize,
}

/// Per-worker bytes in pass one: `FocusStats` (f32 focus + u16 index) plus the
/// four scratch planes the fold walks through.
const PASS1_PER_PX: usize = 6 + 4 + 12 + 4 + 4;
/// Per-worker scratch in pass two, excluding the accumulators.
const PASS2_SCRATCH_PER_PX: usize = 4 + 12 + 4 + 4;
/// One `Estimator`: four f32 sums, a u16 count, and the winner field it was
/// built from (f32 + u16).
const ESTIMATOR_PER_PX: usize = 4 * 4 + 2 + 4 + 2;
/// The extra fine focus plane `--stats` needs in every pass-two worker's
/// scratch. `ThroughFocus`'s own footprint is priced separately because it is
/// per gather rather than per frame.
const FINE_FIELD_PER_PX: usize = 4;

impl Plan {
    fn new(
        frames: usize,
        geom: PlaneGeometry,
        frame_bytes: usize,
        gates: usize,
        gathers: usize,
        roi_bytes: usize,
    ) -> Self {
        let px = geom.pixels();
        let pass1_bytes = px * PASS1_PER_PX + frame_bytes;
        // The statistics ride pass two, so they are priced into pass two and
        // therefore into the worker count. This is the honest place for them:
        // pricing them outside the per-worker term would license more workers
        // than the budget pays for, which is exactly the defect M8 measured in
        // the pre-M8 `buffers` model.
        let stats_bytes = if gathers > 0 {
            px * (FINE_FIELD_PER_PX + gathers * ThroughFocus::bytes_per_pixel())
        } else {
            0
        };
        let pass2_bytes = px * (PASS2_SCRATCH_PER_PX + gates * ESTIMATOR_PER_PX)
            + stats_bytes
            + roi_bytes
            + frame_bytes;
        // The binding pass is whichever needs more per worker, so that one
        // worker count is safe for both and the two passes chunk identically.
        let per_worker = pass1_bytes.max(pass2_bytes);
        let by_memory = (MEMORY_BUDGET_BYTES / per_worker).max(1);
        let by_cpu = std::thread::available_parallelism()
            .map(|v| v.get())
            .unwrap_or(1);
        let workers = by_memory.min(by_cpu).min(frames.max(1));
        let chunk_len = frames.div_ceil(workers);
        Self {
            workers,
            chunks: frames.div_ceil(chunk_len),
            chunk_len,
            pass1_bytes,
            pass2_bytes,
            stats_bytes,
            roi_bytes,
        }
    }

    fn describe(&self) -> String {
        let mut s = format!(
            "workers         : {} chunks of <= {} frames ({} allowed by the {} MB budget, {} by CPU)\n\
             working set     : {:.0} MB/worker pass 1, {:.0} MB/worker pass 2 (buffers only, a \
             LOWER BOUND)",
            self.chunks,
            self.chunk_len,
            self.workers,
            MEMORY_BUDGET_BYTES / (1 << 20),
            std::thread::available_parallelism()
                .map(|v| v.get())
                .unwrap_or(1),
            self.pass1_bytes as f64 / 1e6,
            self.pass2_bytes as f64 / 1e6,
        );
        if self.stats_bytes > 0 {
            s.push_str(&format!(
                "\n  of which stats: {:.0} MB/worker of through-focus sufficient statistics, \
                 CONSTANT in the frame count",
                self.stats_bytes as f64 / 1e6
            ));
        }
        if self.roi_bytes > 0 {
            s.push_str(&format!(
                "\n  of which detail control: {:.1} MB/worker, CONSTANT in the frame count",
                self.roi_bytes as f64 / 1e6
            ));
        }
        s
    }
}

/// Everything a worker needs that is identical across both passes.
struct Ctx<'a> {
    geom: PlaneGeometry,
    levels: Levels,
    noise: &'a NoiseModel,
    live: &'a AtomicUsize,
    peak_live: &'a AtomicUsize,
    /// Per-frame photometric gains, or `None` to merge without a photometric
    /// term. Built between the two passes from flux accumulated in pass one.
    ///
    /// M24 measured real per-frame drift across most of the corpus — 0.91%
    /// peak-to-peak on `109MSDCF`, **11.70% on `coffee-bean`** — which EXIF
    /// does not predict, so it must be fitted from the data. A gated average
    /// that has not corrected an 11.70% gain drift is reading an exposure
    /// change as a signal change.
    photometric: Option<&'a PhotometricMap>,
    /// The bracket's solved geometry, or `None` when merging unregistered.
    ///
    /// M86 measured that these stacks drift 232.7 px (bee-3-cpl) and 299.2 px
    /// (bee-2-cpl) corner-to-corner, so an unregistered merge is combining
    /// frames that do not describe the same scene points. When this is `Some`,
    /// every frame is resampled onto the reference grid before anything reads
    /// it.
    warps: Option<&'a WarpMap>,
    /// Whether [`Ctx::field_for`] should read each frame's mean level for the
    /// `auto` decision. False on every other path, so the cost — one pass over
    /// the G1 sites of the active area — is paid only by the mode that needs
    /// it, and the `off` and `on` paths are untouched.
    measure_drift: bool,
    /// Depth-layer masked selection support, or `None` for the shipped
    /// full-window operator.
    ///
    /// When this is `Some`, [`Ctx::field_for`] elects on
    /// [`FocusField::compute_layered`] and [`regularise_layered`] instead of the
    /// plain pair. Both compute the shipped box mean first and overwrite only
    /// the treated pixels, so a support that treats nothing is byte-identical
    /// to `None`; the distinction here is about **cost**, not behaviour.
    support: Option<&'a LayerSupport>,
    /// Per-pixel selection radius solved from the calibrated noise model
    /// ([`SelectionScale::from_silhouettes`]), or `None` for a fixed window.
    ///
    /// This is the shipping path. When it is `Some`, [`Ctx::field_for`] elects
    /// on [`FocusField::compute_scaled`] and regularises with
    /// [`regularise_guided`] — both cascades of the election adapt, which is
    /// the only configuration that removes the rim rather than relocating it.
    scale: Option<&'a edgeaware::SelectionScale>,
    /// Elect at this radius with the plain shipped operator, ignoring
    /// `support`. Set only by the depth-guide pass, which needs a narrow
    /// window; `None` everywhere else.
    guide_radius: Option<usize>,
    /// The contributed focus operator `--focus` selected, already calibrated by
    /// the host, or `None` for the shipped path.
    ///
    /// It is a `&Registered` and not an `&dyn FocusMeasure` on purpose. A
    /// `Registered` cannot be obtained without the registry having MEASURED the
    /// operator's response SD -- `Calibration` has no public constructor -- so
    /// there is no way to reach this field holding an operator whose gate has
    /// not been calibrated. That is the plugin crate's whole design, carried
    /// intact across the crate boundary rather than re-stated as a convention.
    focus_op: Option<&'a strehl_plugin::registry::Registered>,
}

/// Per-worker scratch, allocated once per chunk and reused across frames.
///
/// Bundled rather than passed loose because both passes need exactly this set
/// and the memory plan prices it as one unit.
struct Scratch {
    luma: Vec<f32>,
    field: FocusField,
    box_scratch: Vec<f32>,
    reg: Vec<f32>,
    /// The fine focus field, allocated only when `--stats` asked for it.
    fine: Vec<f32>,
    /// Per-pixel clip flags for the frame currently in `luma`.
    clipped: Vec<bool>,
    /// Buffers for resampling a frame onto the reference grid. Allocated only
    /// when the merge is registering.
    warp: Option<WarpScratch>,
    /// The mean G1 level of the frame most recently decoded into this scratch,
    /// read from the raw mosaic **before** registration and before any
    /// photometric gain. `None` unless the merge is measuring drift.
    ///
    /// Before the warp on purpose: the drift the decision rule was calibrated
    /// against is a property of the *light*, and reading it after resampling
    /// would make it a property of the alignment solve as well. M103 measured
    /// that the alignment solve already recovers about half of the level
    /// change, so a post-warp reading would systematically under-report.
    drift_level: Option<f64>,
    /// Two planes of working space for [`regularise_layered`]. Empty unless the
    /// merge is electing edge-aware.
    lay_scratch: Vec<f32>,
}

impl Scratch {
    fn new_with_warp(geom: PlaneGeometry, fine: bool, warp: bool) -> Self {
        let px = geom.pixels();
        Self {
            luma: vec![0.0; px],
            field: FocusField::new(geom),
            box_scratch: vec![0.0; px],
            reg: vec![0.0; px],
            fine: if fine { vec![0.0; px] } else { Vec::new() },
            clipped: vec![false; px],
            warp: warp.then(|| WarpScratch::new(geom)),
            drift_level: None,
            lay_scratch: Vec::new(),
        }
    }
}

#[derive(Default, Clone, Copy)]
struct Timings {
    decode: f64,
    work: f64,
}

impl Timings {
    fn add(&mut self, other: Timings) {
        self.decode += other.decode;
        self.work += other.work;
    }
}

impl Ctx<'_> {
    /// Did the alignment solve refuse to place this frame?
    ///
    /// A refused frame is **not** a frame with an identity warp. The solve
    /// could not connect it to the rest of the bracket, so its geometry is
    /// unknown; folding it unregistered would put a mis-registered frame into
    /// the election, which is the defect alignment exists to remove.
    ///
    /// Every pass must ask this and skip identically, or pass two would gate
    /// against a winner field pass one built from a different set of frames.
    fn is_refused(&self, index: u16) -> bool {
        self.warps.is_some_and(|m| {
            m.warps()
                .get(index as usize)
                .is_some_and(|w| w.is_refused())
        })
    }

    /// Decode one frame and produce its regularised focus field into
    /// `scratch.reg`.
    ///
    /// Both passes go through here, which is the point: pass two's gate is only
    /// meaningful if the field it compares was produced by the same arithmetic
    /// that elected the winner in pass one.
    fn field_for(
        &self,
        path: &Path,
        index: u16,
        scratch: &mut Scratch,
        t: &mut Timings,
    ) -> Result<Frame> {
        let t0 = Instant::now();
        let in_flight = self.live.fetch_add(1, Ordering::Relaxed) + 1;
        self.peak_live.fetch_max(in_flight, Ordering::Relaxed);
        let frame = match strehl_raw::decode(path) {
            Ok(f) => f,
            Err(e) => {
                self.live.fetch_sub(1, Ordering::Relaxed);
                return Err(e).with_context(|| format!("frame {index}"));
            }
        };
        t.decode += t0.elapsed().as_secs_f64();

        let t0 = Instant::now();
        if frame.levels != self.levels {
            self.live.fetch_sub(1, Ordering::Relaxed);
            bail!(
                "frame {index} ({}) has levels black {} white {}, but the stack was calibrated at \
                 black {} white {}",
                frame.path.display(),
                frame.levels.black,
                frame.levels.white,
                self.levels.black,
                self.levels.white
            );
        }
        // M125: the drift reading, taken HERE -- after decode, before
        // registration, before any photometric gain -- because that is where
        // M24 took the numbers the decision threshold was calibrated against.
        //
        // Reading it after the warp would make it a function of the alignment
        // solve: M103 measured the solve already recovering about half the
        // level change, so a post-warp reading under-reports drift and would
        // push `auto` toward declining stacks it should take. Reading it after
        // the gain would be circular -- the gain exists to remove exactly this.
        //
        // Costs one pass over the G1 sites of the active area, once per frame,
        // and only when `auto` asked for it.
        scratch.drift_level = if self.measure_drift {
            photometric::g1_mean_above_black(
                &frame.data,
                frame.stride,
                (
                    frame.active.x,
                    frame.active.y,
                    frame.active.width,
                    frame.active.height,
                ),
                self.levels.black,
            )
        } else {
            None
        };
        // Registration happens here, before anything reads a pixel, so that
        // every downstream stage -- focus field, gate, estimator, output --
        // sees frames that describe the same scene points. Doing it here also
        // means the two passes cannot disagree about geometry.
        let mut frame = frame;
        if let Some(map) = self.warps {
            match map.warp(index as usize) {
                Ok(FrameWarp::Placed(t)) => {
                    let scratch_warp = scratch
                        .warp
                        .as_mut()
                        .expect("warp scratch is allocated whenever the merge is registering");
                    if let Err(e) = align_cmd::warp_frame_in_place(
                        &mut frame,
                        *t,
                        self.geom,
                        map.resampler(),
                        scratch_warp,
                    ) {
                        self.live.fetch_sub(1, Ordering::Relaxed);
                        return Err(e);
                    }
                }
                Ok(FrameWarp::Refused(why)) => {
                    self.live.fetch_sub(1, Ordering::Relaxed);
                    // Unreachable: every caller skips refused frames via
                    // `is_refused`. Kept so a new pass that forgets to skip
                    // fails loudly instead of merging unknown geometry.
                    bail!(
                        "frame {index} was refused by the alignment solve ({why}) but \
                         reached field_for; a merge pass is missing its is_refused skip"
                    );
                }
                Err(e) => {
                    self.live.fetch_sub(1, Ordering::Relaxed);
                    return Err(e.into());
                }
            }
        }
        // Photometric normalisation, at the seam, AFTER registration so the
        // gain and the geometry describe the same frame, and BEFORE the focus
        // measure so the field, the gate and the estimator all see normalised
        // data (M99 §13.2).
        //
        // The frame is scaled and the noise model is scaled with it. That
        // second half is not optional: the model is
        // `sigma^2(S) = g*S + (RN*g)^2`, so scaling data by `c` without
        // scaling the model under-estimates sigma by between sqrt(c) and c --
        // up to 17% on the measured lavendar-cpl gain span -- and the gate,
        // which is calibrated in units of focus noise, then fires too readily
        // on exactly the frames that were brightened. M99 calls this "the
        // single most important sentence in this patch".
        //
        // Because focus is `contrast / sigma`, scaling both leaves the focus
        // response EXACTLY invariant, which is why this is election-neutral by
        // construction: M99 measured 34 re-elected pixels of 8.25M. A
        // mis-propagated variant re-elects 40.13%.
        let scaled_noise;
        let mut noise = self.noise;
        if let Some(map) = self.photometric {
            match map.gain(index as usize) {
                Ok(g) if g != 1.0 => {
                    photometric::apply_to_u16(
                        &mut frame.data,
                        self.levels.black,
                        self.levels.white,
                        g,
                    );
                    scaled_noise = photometric::scale_noise_model(self.noise, g);
                    noise = &scaled_noise;
                }
                // A frame the fit refused (clipped, or no usable flux) is
                // merged UNCORRECTED rather than dropped: its geometry is
                // still good, and gain 1.0 is exactly the status quo for it.
                // The refusal is reported once, before the passes run.
                _ => {}
            }
        }
        let frame = frame;
        green_luma_with_clip(
            &frame,
            self.levels.black,
            CONTAINER_MAX_DN,
            &mut scratch.luma,
            &mut scratch.clipped,
        );
        if scratch.fine.is_empty() {
            match (self.guide_radius, self.scale, self.support) {
                (Some(r), _, _) => scratch.field.compute_at_radius(&scratch.luma, noise, r),
                (None, Some(s), _) => match self.focus_op {
                    // The DEFAULT estimator arm (acuity is on unless
                    // STREHL_EDGE_AWARE=0), so this is the one that has to
                    // carry --focus for the flag to mean anything in the
                    // shipping configuration.
                    Some(op) => {
                        scratch.field.compute_scaled_with_measure(
                            op.measure(),
                            &scratch.luma,
                            noise,
                            s,
                        );
                    }
                    None => scratch.field.compute_scaled(&scratch.luma, noise, s),
                },
                // The plugin seam, and the ONLY arm that has one. The other
                // three reach Tenengrad-specific entry points -- a scaled
                // window, a layered support, a fixed guide radius -- that take
                // no operator, so `run_estimator` refuses `--focus` in
                // combination with them rather than accepting the flag and
                // electing on the shipped operator anyway.
                //
                // `compute_with_measure` is the same `run_measure` the shipped
                // path goes through: `compute` -> `compute_at_radius` ->
                // `compute_with_measure(&Tenengrad::at_radius(r))`. There is
                // one pipeline, not two that agree.
                (None, None, None) => match self.focus_op {
                    Some(op) => {
                        scratch
                            .field
                            .compute_with_measure(op.measure(), &scratch.luma, noise);
                    }
                    None => scratch.field.compute(&scratch.luma, noise),
                },
                (None, None, Some(s)) => scratch.field.compute_layered(&scratch.luma, noise, s),
            }
        } else {
            // One shared gradient pass produces both scales. The selection field
            // is bit-identical either way — pinned by
            // `through_focus::tests::gathering_statistics_cannot_move_the_selection_field`
            // — so turning statistics on cannot move the merge.
            scratch
                .field
                .compute_with_fine(&scratch.luma, noise, STATS_RADIUS, &mut scratch.fine);
        }
        match self.support.filter(|_| self.guide_radius.is_none()) {
            None if self.scale.is_some() && self.guide_radius.is_none() => {
                // The guided regulariser, at the SAME nominal scale as the
                // shipped box. Away from a luma step this is the shipped
                // operator; at an occluding silhouette it stops instead of
                // averaging across, which is what stops the narrow selection
                // window's win being undone by the second cascade.
                let px = self.geom.pixels();
                if scratch.lay_scratch.len() != 3 * px {
                    scratch.lay_scratch = vec![0.0; 3 * px];
                }
                let (tmp, rest) = scratch.lay_scratch.split_at_mut(px);
                let (dom, extra) = rest.split_at_mut(px);
                regularise_guided(
                    scratch.field.values(),
                    &scratch.luma,
                    self.geom,
                    extra,
                    tmp,
                    dom,
                    &mut scratch.reg,
                );
            }
            None => match self.guide_radius {
                // The guide's regulariser is capped to the guide's own window,
                // or the radius-8 box would displace the step it is looking for.
                Some(r) => regularise_at(
                    scratch.field.values(),
                    self.geom,
                    r,
                    &mut scratch.box_scratch,
                    &mut scratch.reg,
                ),
                None => regularise(
                    scratch.field.values(),
                    self.geom,
                    &mut scratch.box_scratch,
                    &mut scratch.reg,
                ),
            },
            // Both ends of the election's box cascade have to be told about the
            // depth step. An edge-aware focus window under a radius-8
            // regulariser just re-manufactures the rim at the regulariser's own
            // scale.
            Some(s) => {
                let px = self.geom.pixels();
                if scratch.lay_scratch.len() != 2 * px {
                    scratch.lay_scratch = vec![0.0; 2 * px];
                }
                let (tmp, acc) = scratch.lay_scratch.split_at_mut(px);
                regularise_layered(
                    scratch.field.values(),
                    self.geom,
                    s,
                    &mut scratch.box_scratch,
                    tmp,
                    acc,
                    &mut scratch.reg,
                );
            }
        }
        t.work += t0.elapsed().as_secs_f64();
        Ok(frame)
    }
    fn release(&self, frame: Frame) {
        drop(frame);
        self.live.fetch_sub(1, Ordering::Relaxed);
    }
}

/// Environment switch for the edge-aware election (BUILD-HALO).
///
/// An environment variable rather than a flag for the same reason
/// `STREHL_ALIGN` and `STREHL_FIX_HALO` are: the subcommand definition in
/// `main.rs` is owned by another agent tonight. The flag is the better
/// long-term home.
pub const EDGE_AWARE_ENV: &str = "STREHL_EDGE_AWARE";
/// Override for the depth-step tolerance, in frames. See [`edge_tau`].
pub const EDGE_TAU_ENV: &str = "STREHL_EDGE_TAU";
/// Override for the confidence veto, in multiples of the plane's own
/// low-percentile guide response. Default 2.0.
pub const EDGE_CONF_ENV: &str = "STREHL_EDGE_CONF";

/// Radius the depth guide elects at.
///
/// Narrow on purpose. The shipped merge's own winner field has its depth step
/// displaced outward by exactly one window radius — that displacement IS the
/// halo — so a guide elected at 13 px cannot locate the silhouette the support
/// has to avoid. 4 px carries a ~5 px step of its own, well inside the 13 px
/// the masking has to reach.
const GUIDE_RADIUS: usize = 4;

/// Render exactly one frame of the bracket, by index, with no election at all.
pub const ONLY_FRAME_ENV: &str = "STREHL_ONLY_FRAME";

/// Restrict the bracket to a single frame, for diagnosis only.
///
/// # Why this exists
///
/// Every halo argument this build has made compares one *merge* against
/// another, and every such comparison can only see what the **election** does.
/// That is structurally unable to answer the question that decides the whole
/// plan: is the bright aura around a subject something we *chose*, or something
/// the *lens* did?
///
/// A single frame has no election — one frame is trivially its own winner at
/// every pixel — so whatever aura survives here is optical, and no selection
/// strategy whatsoever can remove it. Conversely an aura that is present in the
/// merge and absent from every single frame is entirely ours.
///
/// This is a diagnostic, not a feature: it is an environment variable rather
/// than a flag precisely because it produces a deliberately wrong picture, and
/// the number it takes is a raw bracket index whose meaning depends on the
/// capture order of the directory being read.
fn only_frame(paths: Vec<std::path::PathBuf>) -> Vec<std::path::PathBuf> {
    let Ok(raw) = std::env::var(ONLY_FRAME_ENV) else {
        return paths;
    };
    let k: usize = raw
        .trim()
        .parse()
        .unwrap_or_else(|_| panic!("{ONLY_FRAME_ENV}={raw:?} is not a frame index"));
    assert!(
        k < paths.len(),
        "{ONLY_FRAME_ENV}={k} but the bracket has {} frames",
        paths.len()
    );
    eprintln!(
        "{ONLY_FRAME_ENV}={k}: rendering 1 of {} frames, NO election -- diagnostic only",
        paths.len()
    );
    vec![paths[k].clone()]
}

fn edge_conf() -> f32 {
    env_num(EDGE_CONF_ENV, 2.0)
}

fn env_num(key: &str, default: f32) -> f32 {
    match std::env::var(key) {
        Err(_) => default,
        Ok(raw) => raw
            .trim()
            .parse()
            .unwrap_or_else(|_| panic!("{key}={raw:?} is not a number")),
    }
}

/// Which edge-aware election is in force.
#[derive(Copy, Clone, PartialEq, Eq, Debug)]
enum EdgeArm {
    /// The shipped fixed-window operator. An A/B baseline, not a default.
    Off,
    /// Per-pixel radius solved from the noise model, plus the luma-guided
    /// regulariser. **The default.**
    Acuity,
    /// The depth-layer masked support. Superseded — kept switchable because it
    /// is the arm every earlier measurement in this build was taken against,
    /// and those comparisons have to stay reproducible.
    Layer,
}

/// The edge-aware election is **ON by default**.
///
/// It was behind an opt-in env var while it was being built, and the direct
/// consequence was that every render the owner actually looked at still had the
/// halo in it — the fix was measured, committed, reported, and never once
/// applied to a picture anybody saw. An environment variable is an A/B
/// mechanism. It is not a shipping mechanism, and treating it as one cost this
/// build a full cycle of "why does the render still look like that".
///
/// So the default is on, and the variable now selects an *arm*:
///
/// | `STREHL_EDGE_AWARE` | arm |
/// | --- | --- |
/// | unset, `1`, `on`, `true`, `acuity` | adaptive radius (shipping) |
/// | `0`, `off`, `false` | shipped fixed window |
/// | `layer` | the superseded masked-support arm |
/// Which election arm ships.
///
/// # This shipped ON and is back OFF, on a do-no-harm rejection
///
/// The adaptive-radius arm reduces the halo -- the broad aura on `bee-2-cpl` is
/// gone with it and the `off` arm's rim on
/// `flower-bud-with-background-fern-cpl` is both thicker and carries a dark band
/// the `on` arm removes. It ships **off** anyway, because it fails the texture
/// guard.
///
/// `couch-fibers-cpl` is dense fibre filling the frame with **no depth
/// silhouettes anywhere**, and it renders well on the shipped path. Rendered
/// `off` and `on` from one pinned binary and judged at 100% -- same crop origin,
/// same display gain, arms sharing a pixel grid -- the `on` arm is visibly
/// **softer**: adjacent filaments less separated, specular glints along the
/// fibres duller, micro-contrast down. The standing rule is that a change which
/// degrades a good subject is rejected regardless of what it does to the halo,
/// and this one does.
///
/// It is invisible at the 1400 px full frame, because downsampling is a low-pass
/// filter and the loss is high-frequency. It has to be judged at 1:1.
///
/// # The cause, which is also section 16's cause
///
/// [`SelectionScale::from_silhouettes`](strehl_core::edgeaware::SelectionScale::from_silhouettes)
/// collapses the radius where the guide varies locally. On this subject every
/// pixel is a depth step -- fibres at many depths interleaved at pixel scale --
/// so it collapses nearly everywhere, and a 1 px focus measure on a noisy
/// texture is a bad estimator.
///
/// **SUPERSEDED BY MEASUREMENT — that is no longer what happens.** The veto
/// added afterwards fixed it, and fixed it so thoroughly that the rule now has
/// the opposite problem. Measured on this subject from one binary:
///
/// ```text
/// collapse veto : 86101 px admitted (1.04% of plane)
/// by radius     : r1 0.00%  r2 0.00%  r4 0.02%  r8 0.05%  r13 99.93%
/// ```
///
/// The geometric rule is now very nearly **inert** here -- 99.93% of the frame
/// elects at the shipped 13 px, because the veto refuses the collapse wherever
/// no second layer is resolvable, which on a single-depth texture is almost
/// everywhere. So the softening this section describes is real but its cause is
/// the reverse of what is written above: not a 1 px window on noisy texture, but
/// a 13 px window on ALL texture.
///
/// That is why deleting the noise-driven shrink cost the library 6.6% gradient
/// RMS. With it gone there was nothing left to adapt the window on a subject
/// without silhouettes. Restoring it moves this subject to r1 45.86% / r2 25.30%
/// / r4 17.93% and recovers **+6.56%** at viewing scale, visibly at 1:1.
/// See `experiments/BUILD-HALO/acuity_measure.py`.
///
/// The paragraph is kept rather than rewritten because the reasoning that
/// follows it -- "collapse only where collapsing buys something" -- is what
/// produced the veto and is still correct. Only its factual premise expired.
///
/// That is the same defect as the dead-ground over-collapse, from the other
/// side. Over dead ground the guide is noise; over dense texture the steps are
/// real. In both cases collapsing **buys nothing** and costs the estimator. The
/// rule needs to be "collapse only where collapsing buys something" -- at a
/// genuine occluding boundary, where a large window would straddle two depths
/// that are actually separated. Local guide variation cannot tell that from
/// either failure, and every veto tried so far has been an attempt to patch that
/// one deficiency from outside.
///
/// Turn it back on here, not by changing a default elsewhere, once the rule
/// distinguishes those cases and `couch-fibers-cpl` is no worse at 100%.
fn edge_aware_arm() -> EdgeArm {
    match std::env::var(EDGE_AWARE_ENV).ok().as_deref().map(str::trim) {
        None | Some("") | Some("1") | Some("on") | Some("true") | Some("acuity") => EdgeArm::Acuity,
        Some("0") | Some("off") | Some("false") => EdgeArm::Off,
        Some("layer") => EdgeArm::Layer,
        Some(other) => panic!(
            "{EDGE_AWARE_ENV}={other:?} is not a known arm; expected one of \
             on/off/acuity/layer"
        ),
    }
}

/// Confidence the acuity term demands before it hands a pixel a smaller
/// window, in standard deviations of a difference of two responses.
///
/// **Deliberately the same number as [`Gate::DEFAULT_GATE`], and for the same
/// reason.** The gate asks "are these two frames distinguishable at this
/// pixel?"; the radius rule asks "is this pixel's peak distinguishable from its
/// own baseline at this radius?". Both are the same question about the same
/// noise model, so a second, independently-tuned constant here would be a
/// second calibration of one physical quantity — exactly the failure mode this
/// project exists to avoid. It is not a free parameter and it should not be
/// swept.
const ACUITY_MARGIN: f32 = strehl_core::merge::DEFAULT_GATE;

/// Whether the noise-driven window shrink runs on top of the geometric cap.
///
/// `STREHL_ACUITY=0` disables it, which is the ONLY reason this switch exists:
/// `57e4554` deleted the term after measuring one subject's background noise,
/// and a 26-subject gallery delta then charged the deletion **-6.6% gradient
/// RMS**. Both arms have to be renderable **from one binary** or the comparison
/// re-acquires the build-drift confound that made the original deletion look
/// free. Default ON.
const ACUITY_ENV: &str = "STREHL_ACUITY";

fn acuity_shrink() -> bool {
    !matches!(
        std::env::var(ACUITY_ENV).ok().as_deref().map(str::trim),
        Some("0" | "off" | "no" | "false")
    )
}

/// How many frames of guide variation a support box may span before it is
/// judged to cross a depth discontinuity.
///
/// **Scaled from the bracket, not carried across stacks** (AGENTS.md: never
/// carry a threshold across stacks). The default is an eighth of the guide
/// winner field's own robust span, floored at 4 frames. A tilted subject sweeps
/// the winner field smoothly and must not read as a step: at the shipped radius
/// a box spans 27 px, so a tilt of one frame per pixel spans 26 frames, and an
/// eighth of a full 299-frame bracket clears that comfortably. A genuine
/// occluding silhouette jumps most of the bracket in a pixel or two.
fn edge_tau(guide: &[u16]) -> f32 {
    if let Ok(raw) = std::env::var(EDGE_TAU_ENV) {
        let v: f32 = raw
            .trim()
            .parse()
            .unwrap_or_else(|_| panic!("{EDGE_TAU_ENV}={raw:?} is not a number"));
        assert!(v > 0.0, "{EDGE_TAU_ENV} must be positive");
        return v;
    }
    let mut v: Vec<u16> = guide.iter().copied().filter(|&k| k != u16::MAX).collect();
    if v.is_empty() {
        return 4.0;
    }
    v.sort_unstable();
    let q = |f: f64| f32::from(v[((v.len() - 1) as f64 * f) as usize]);
    // Robust span, not max - min: a handful of pixels electing frame 0 or
    // frame N-1 out of noise would otherwise set the tolerance for the plane.
    ((q(0.99) - q(0.01)) / 8.0).max(4.0)
}

/// Elect a winner field at [`edgeaware::GUIDE_LEVEL`] to locate depth steps.
///
/// This is a **third pass over the frames** and it is the price of the fix.
/// It exists because the shipped winner field cannot locate its own silhouettes:
/// it is haloed by exactly one window radius, so its depth steps sit 13 px into
/// the background and a support truncated at them still swallows the foreground
/// (see `edgeaware`'s module header, and the BUILD-HALO ladder that measured the
/// displacement).
///
/// It folds nothing but [`FocusStats`] — no flat ROI, no flux, no drift, no
/// clip census — because the only thing read off it is `best_index`.
/// Directory to write the bimodality diagnostic into, if asked.
///
/// The detector costs a `frames`-independent 12 B/px riding the guide's decode,
/// but it is still work nobody needs on a normal render, so it is off unless
/// this names somewhere to put the answer.
pub const BIMODAL_DUMP_ENV: &str = "STREHL_BIMODAL_DUMP";

fn bimodal_dump() -> Option<std::path::PathBuf> {
    std::env::var_os(BIMODAL_DUMP_ENV).map(std::path::PathBuf::from)
}

/// Answer one question: **does the through-focus response go bimodal on the
/// pixels the masked-support fix still fails?**
///
/// The two survivors are the tight bright rim at the silhouette and the blobs
/// at the fix's coverage boundary, and §10.3 argued both are the same wall —
/// a 13 px window near a silhouette does not *contain* enough background to
/// reconstruct background from. If that is right, those pixels are exactly the
/// ones whose through-focus curve has two peaks: one where the foreground came
/// sharp, one where the background did. So this cross-tabulates prominence
/// against `blend`, which is where the fix reaches.
///
/// A detector that fires everywhere is useless and a detector that fires
/// nowhere kills the forward model, so both are reported rather than
/// summarised into a single number.
/// Mandate (B)'s first deliverable: **where does the detector fire?**
///
/// Writes full-plane maps of the mode statistics and the selection radius, so
/// the answer can be looked at as a picture over the whole subject rather than
/// inferred from a table at frozen ROIs. Judging on crops is how the severity
/// of the halo itself stayed hidden for a week, and the same mistake is
/// available here.
///
/// Reports the firing rate against the **adaptive radius**, which is the
/// question that decides mandate (B). If bimodality concentrates where the
/// radius rule had to collapse the window, those pixels are exactly the ones
/// with no clean background sample in any frame, and unmixing is the only thing
/// left that can help them. If it fires everywhere, or nowhere in particular,
/// the two-layer model is wrong for this data and must not be forced.
fn report_bimodality_scaled(
    modes: &BimodalStats,
    scale: &edgeaware::SelectionScale,
    guide: &[u16],
    geom: PlaneGeometry,
    dir: &Path,
) -> Result<()> {
    let prom = modes.second_mode_z();
    let first = modes.first_mode_z();
    let levels = scale.levels();
    std::fs::create_dir_all(dir).with_context(|| format!("creating {}", dir.display()))?;

    const FIRES: f32 = 1.5;
    // Bucket by how far the radius rule had to collapse the window: the small
    // radii are hard against a silhouette, the full radius is untouched ground.
    let mut buckets = vec![(0usize, 0.0f64, 0usize); edgeaware::LEVEL_RADII.len()];
    for i in 0..geom.pixels() {
        let b = levels[i] as usize;
        buckets[b].0 += 1;
        buckets[b].1 += f64::from(prom[i]);
        // BOTH modes must clear the baseline. Requiring only the second is the
        // defect that made the first detector fire on 54.2% of clean ground:
        // where neither peak is real the ratio tends to 1 by noise alone.
        if prom[i] >= FIRES && first[i] >= FIRES {
            buckets[b].2 += 1;
        }
    }
    eprintln!("--- where the bimodality detector fires, by selection radius (MEASURED) ---");
    for (b, &(n, sum, hits)) in buckets.iter().enumerate() {
        if n == 0 {
            continue;
        }
        eprintln!(
            "r{:<3} : {:>7.3}% of plane   mean z2 {:.3}   fires {:.2}%",
            edgeaware::LEVEL_RADII[b],
            100.0 * n as f64 / geom.pixels() as f64,
            sum / n as f64,
            100.0 * hits as f64 / n as f64
        );
    }
    eprintln!();

    // Full-plane maps, so a full-frame overlay can be built. Raw u16 LE with
    // the scaling stated in the log rather than baked into a picture.
    let dump = |name: &str, v: &[f32], full: f32| -> Result<()> {
        let p = dir.join(name);
        let mut raw = Vec::with_capacity(v.len() * 2);
        for &x in v {
            let q = ((x / full).clamp(0.0, 1.0) * 65535.0) as u16;
            raw.extend_from_slice(&q.to_le_bytes());
        }
        std::fs::write(&p, &raw).with_context(|| format!("writing {}", p.display()))?;
        eprintln!(
            "wrote {}  ({}x{} u16 LE raw, full scale = {full})",
            p.display(),
            geom.width,
            geom.height
        );
        Ok(())
    };
    dump("second_mode_z.raw", &prom, 6.0)?;
    dump("first_mode_z.raw", &first, 6.0)?;
    let lv: Vec<f32> = levels
        .iter()
        .map(|&l| edgeaware::LEVEL_RADII[l as usize] as f32)
        .collect();
    dump("radius.raw", &lv, strehl_core::focus::WINDOW_RADIUS as f32)?;
    let g: Vec<f32> = guide
        .iter()
        .map(|&k| if k == u16::MAX { 0.0 } else { f32::from(k) })
        .collect();
    let gmax = g.iter().copied().fold(1.0f32, f32::max);
    dump("guide.raw", &g, gmax)?;
    eprintln!();
    Ok(())
}

fn report_bimodality(
    modes: &BimodalStats,
    support: &LayerSupport,
    guide: &[u16],
    geom: PlaneGeometry,
    dir: &Path,
) -> Result<()> {
    let prom = modes.second_mode_z();
    let first = modes.first_mode_z();
    let sep = modes.separation();
    let blend = support.blend();
    std::fs::create_dir_all(dir).with_context(|| format!("creating {}", dir.display()))?;

    // Three populations, by how far the fix reaches. "Boundary" is the blob
    // population: guards wanted it, the layer floor took it back.
    let mut buckets = [(0usize, 0.0f64, 0usize); 3];
    const FIRES: f32 = 1.5;
    for i in 0..geom.pixels() {
        let b = match blend[i] {
            x if x <= 0.001 => 0,
            x if x >= 0.999 => 2,
            _ => 1,
        };
        buckets[b].0 += 1;
        buckets[b].1 += f64::from(prom[i]);
        if prom[i] >= FIRES {
            buckets[b].2 += 1;
        }
    }

    eprintln!("--- bimodality of the through-focus response (MEASURED) ---");
    eprintln!(
        "detector        : two strongest peaks >= {} frames apart in the NARROW (r={GUIDE_RADIUS}) \
         response; significance of the SECOND peak in SDs of the pixel's own through-focus curve",
        edgeaware::MODE_SEPARATION
    );
    eprintln!(
        "cost            : {:.1} MB, constant in the {} frames folded",
        modes.allocated_bytes() as f64 / 1e6,
        modes.frames_folded()
    );
    for (b, name) in ["untreated", "boundary", "treated"].iter().enumerate() {
        let (n, sum, fired) = buckets[b];
        if n == 0 {
            eprintln!("{name:<16}: none");
            continue;
        }
        eprintln!(
            "{name:<16}: {:>7.3}% of plane   mean second-mode z {:.3}   fires (>={FIRES}) on {:.2}% \
             of them",
            100.0 * n as f64 / geom.pixels() as f64,
            sum / n as f64,
            100.0 * fired as f64 / n as f64
        );
    }
    eprintln!(
        "  READ          : if the boundary and treated rows fire far above the untreated row, \
         the two-layer model holds where the fix fails and unmixing is worth building. If every \
         row is alike, the detector cannot discriminate and the model is wrong too."
    );

    // 16-bit, because the whole point is to look at it and an 8-bit
    // prominence map would quantise the very gradient being judged.
    let quant = |v: &[f32], scale: f32| -> Vec<u16> {
        v.iter()
            .map(|&x| (x * scale).clamp(0.0, 65535.0) as u16)
            .collect()
    };
    let (w, h) = (geom.width as u32, geom.height as u32);
    for (name, data) in [
        ("bimodal-second-mode-z.tif", quant(&prom, 6553.5)),
        ("bimodal-first-mode-z.tif", quant(&first, 6553.5)),
        (
            "bimodal-mode-balance.tif",
            quant(&modes.mode_balance(), 65535.0),
        ),
        (
            "bimodal-separation.tif",
            sep.iter().map(|&s| s.saturating_mul(256)).collect(),
        ),
        ("edge-aware-blend.tif", quant(blend, 65535.0)),
        // The depth map the whole argument is about. Without it "distance from
        // the silhouette" has to be guessed from the render, and the halo is
        // precisely the thing that makes the render an unreliable guide to
        // where the silhouette is.
        (
            "guide-winner.tif",
            guide.iter().map(|&k| k.saturating_mul(64)).collect(),
        ),
    ] {
        let path = dir.join(name);
        image_out::write_gray16(&path, w, h, &data)?;
        eprintln!("wrote           : {}", path.display());
    }
    eprintln!();
    Ok(())
}

fn guide_winner_field(
    paths: &[std::path::PathBuf],
    plan: &Plan,
    ctx: &Ctx<'_>,
    geom: PlaneGeometry,
    bimodal: bool,
) -> Result<(Vec<u16>, Vec<f32>, Option<BimodalStats>, Timings)> {
    let out = paths
        .par_chunks(plan.chunk_len)
        .enumerate()
        .map(
            |(ci, chunk)| -> Result<(FocusStats, Option<BimodalStats>, Timings)> {
                let first_index = (ci * plan.chunk_len) as u16;
                let mut stats = FocusStats::new(geom);
                // Rides the guide's decode. The detector needs the NARROW field
                // for the same reason the guide does: a 13 px window smears the
                // foreground and background modes into a single peak, which is
                // precisely the confusion under investigation.
                let mut modes = bimodal.then(|| BimodalStats::new(geom));
                let mut scratch = Scratch::new_with_warp(geom, false, ctx.warps.is_some());
                let mut t = Timings::default();
                for (offset, path) in chunk.iter().enumerate() {
                    let index = first_index + offset as u16;
                    // The guide must skip exactly the frames the merge skips, or it
                    // would locate silhouettes in a bracket the election never sees.
                    if ctx.is_refused(index) {
                        continue;
                    }
                    let frame = ctx.field_for(path, index, &mut scratch, &mut t)?;
                    ctx.release(frame);
                    stats
                        .fold(index, &scratch.reg)
                        .map_err(|e| map_dim_err(index, e))?;
                    if let Some(m) = modes.as_mut() {
                        m.fold(index, &scratch.reg)
                            .map_err(|e| anyhow::anyhow!("frame {index}: {e}"))?;
                    }
                }
                Ok((stats, modes, t))
            },
        )
        .reduce_with(|a, b| match (a, b) {
            (Ok((mut sa, mut ma, mut ta)), Ok((sb, mb, tb))) => {
                sa.absorb(&sb).map_err(|e| map_dim_err(0, e))?;
                if let (Some(x), Some(y)) = (ma.as_mut(), mb.as_ref()) {
                    x.absorb(y)
                        .map_err(|e| anyhow::anyhow!("bimodality merge: {e}"))?;
                }
                ta.add(tb);
                Ok((sa, ma, ta))
            }
            (Err(e), _) | (Ok(_), Err(e)) => Err(e),
        })
        .expect("at least one chunk")?;
    Ok((
        out.0.best_index().to_vec(),
        out.0.best_focus().to_vec(),
        out.1,
        out.2,
    ))
}

struct Pass1 {
    stats: FocusStats,
    /// Per-frame flux over the fixed low-detail region, for the photometric    /// fit. Empty unless the photometric term was asked for. One `Flux` per
    /// frame decoded by this worker, so it is constant in the region size.
    flux: Vec<(u16, Flux)>,
    /// Census of samples pinned at the container maximum. Two bytes per pixel,
    /// constant in the frame count, so the ratchet is untouched.
    clip: ClipCensus,
    /// The middle frame's flat and detail ROIs, kept by whichever worker
    /// decoded it. `flat` now feeds the LEGACY raw ratio only; the noise
    /// invariant references `flat_frames` instead.
    flat: Option<Vec<f32>>,
    /// `(frame index, flat-ROI moments)` for **every** frame. Three `f64` per
    /// frame, so it is constant in the ROI size and irrelevant to the ratchet.
    /// Fact 441: one privileged denominator moves the published ratio 1.60x, so
    /// there is no longer a privileged denominator to move.
    flat_frames: Vec<(u16, FrameFlat)>,
    /// Per-frame mean levels for the `auto` decision. One `f64` per frame, so
    /// it is constant in the frame size. Empty unless the mode is `auto`.
    drift: photometric::LevelDrift,
    t: Timings,
}

struct Pass2 {
    est: Vec<Estimator>,
    /// A compact gate-zero reference over only the two requested ROIs. It is
    /// read from the completed pass-one winner map and never touches `est`.
    selector: Option<SelectorRois>,
    /// The through-focus sufficient statistics, and their permutation placebo.
    /// Both `None` unless `--stats` was passed.
    tf: Option<ThroughFocus>,
    placebo: Option<ThroughFocus>,
    t: Timings,
}

fn map_dim_err(index: u16, e: Error) -> anyhow::Error {
    match e {
        Error::DimensionMismatch { got, want, .. } => {
            anyhow::anyhow!("frame {index} has plane geometry {got:?}, expected {want:?}")
        }
        other => anyhow::anyhow!(other),
    }
}

/// Environment override naming the warp sidecar the merge must consume.
///
/// [`align_cmd::load_or_solve`] discovers a sidecar *beside the capture* and
/// caches a fresh solve there on a miss. That is the right behaviour for a
/// cache, but it cannot serve three things M97 needs:
///
///   1. **A sidecar that is not the one the solver would produce.** Every
///      planted control here — jittered placements, an identity map, a map
///      belonging to a different bracket — is a file, and the merge has to be
///      pointable at it.
///   2. **A read-only corpus.** The caching write lands inside the capture
///      directory, so merely *rendering* a bracket mutates it. Measured: it
///      created `warpmap.txt` under two of the owner's captures. When this
///      variable is set nothing is written anywhere.
///   3. **Refusal instead of recovery.** `load_or_solve` answers a bad sidecar
///      by re-solving, which is correct for a cache and wrong for a file the
///      operator named: silently rendering a *different* registration than the
///      one requested would make every control here unfalsifiable. Every
///      failure below is therefore hard.
pub const WARPMAP_ENV: &str = "STREHL_WARPMAP";

/// Resolve the bracket's registration: an explicitly named sidecar if
/// [`WARPMAP_ENV`] is set, otherwise the normal discover-or-solve path.
///
/// `resampler` is what `--resampler` asked for. It reaches the gather only
/// through the solve path, because a named sidecar already records the kernel it
/// was solved with and that record wins — the merge gathers with
/// `map.resampler()`. That is deliberate (it is the method M118's D4 depends
/// on), so the disagreement is **reported** rather than either silently
/// dropped or turned into a refusal that would break an existing measurement
/// route.
/// Say which channel chose the coverage mode, but **only when one did**.
///
/// Silent on [`SettingSource::Default`], which is every run that does not
/// mention `--cover` or `STREHL_COVER`, so the default banner is exactly the
/// banner it was before this mode existed. When somebody does ask, the run's
/// own record has to name the channel: an argv records what the caller said and
/// only the run can record what it resolved, and those differ exactly when a
/// default is doing the work.
fn cover_mode_line(opts: &MergeOptions) {
    if !opts.cover_source.asked() {
        return;
    }
    eprintln!(
        "coverage mode   : {} -- {}",
        opts.cover.name(),
        opts.cover_source
            .describe(align_cmd::COVER_FLAG, align_cmd::COVER_ENV)
    );
}

fn alignment_for(
    dir: &Path,
    paths: &[PathBuf],
    resampler: Resampler,
) -> Result<Option<(WarpMap, &'static str)>> {
    alignment_for_observed(dir, paths, resampler, None)
}

fn alignment_for_observed(
    dir: &Path,
    paths: &[PathBuf],
    resampler: Resampler,
    progress: Option<&crate::ui_progress::Progress>,
) -> Result<Option<(WarpMap, &'static str)>> {
    let Some(explicit) = std::env::var_os(WARPMAP_ENV) else {
        return match progress {
            Some(progress) => {
                align_cmd::load_or_solve_observed(dir, paths, 0, resampler, Some(progress))
            }
            None => align_cmd::load_or_solve(dir, paths, 0, resampler),
        };
    };
    // `STREHL_ALIGN=0` still wins, so an unregistered baseline can be rendered
    // without first unsetting the override.
    if !align_cmd::align_enabled() {
        if let Some(progress) = progress {
            progress.alignment_result("off", 0, 0, 0);
        }
        return Ok(None);
    }
    if let Some(progress) = progress {
        progress.alignment_phase("cache", paths.len());
    }
    let path = PathBuf::from(explicit);
    let map = WarpMap::load(&path).with_context(|| {
        format!(
            "loading the warp sidecar named by {WARPMAP_ENV}: {}",
            path.display()
        )
    })?;
    let name = dir
        .file_name()
        .map(|s| s.to_string_lossy().into_owned())
        .unwrap_or_default();
    let identity = StackIdentity::from_paths(&name, paths)?;
    map.check_stack(&identity).with_context(|| {
        format!(
            "the sidecar named by {WARPMAP_ENV} ({}) was not fitted on this bracket",
            path.display()
        )
    })?;
    ensure!(
        map.len() == paths.len(),
        "the sidecar named by {WARPMAP_ENV} ({}) has {} frames but the bracket has {}",
        path.display(),
        map.len(),
        paths.len()
    );
    // A named ordinary map must declare the current connectivity policy.
    // Unlike a cache miss, this is a hard refusal: never replace an explicitly
    // requested registration. Nonordinary research/planted maps stay explicit
    // operator choices; their provenance does not claim the ordinary policy.
    ensure!(
        align_cmd::ordinary_map_policy(&map) != align_cmd::OrdinaryMapPolicy::Legacy,
        "the sidecar named by {WARPMAP_ENV} ({}) declares legacy ordinary alignment \
         policy S3-ba-unit; regenerate it with strehl align before using it as an \
         ordinary measured-component map; no replacement was written",
        path.display()
    );
    // Never silently. The sidecar's kernel is the one that gathers, so if it is
    // not the one asked for, say which won: a flag that parses and is then
    // ignored is indistinguishable from a flag that works, and this project has
    // shipped that failure before.
    if map.resampler() != resampler {
        eprintln!(
            "alignment      : --resampler asked for {resampler:?} but the sidecar named by \
             {WARPMAP_ENV} was solved with {:?}; THE SIDECAR WINS. Unset {WARPMAP_ENV} to \
             let --resampler choose.",
            map.resampler()
        );
    }
    if let Some(progress) = progress {
        progress.alignment_result(
            "override",
            map.provenance().reference,
            map.placed_count(),
            map.refused_count(),
        );
        progress.unplaced_frames(&map);
    }
    Ok(Some((map, "sidecar-override")))
}

/// Refuse restoration when the gather has no linear response to invert.
///
/// This is called immediately before each [`strehl_core::restore::RestorePlan`]
/// construction. Continuing with ordinary Catmull-Rom's response would be a
/// silent kernel substitution, not a conservative approximation.
fn ensure_restoration_supported(resampler: Resampler) -> Result<()> {
    ensure!(
        strehl_core::restore::restoration_supported(resampler),
        "restoration requested for {resampler:?}, but clamped-catmull is nonlinear and has \
         no shift-invariant MTF to invert; refusing rather than restoring the wrong kernel"
    );
    Ok(())
}

/// The environment variable that asks for an election map without a flag.
const ELECTION_ENV: &str = "STREHL_DUMP_ELECTION";

/// Where to write the election map, if anywhere: `--index-map` wins, then
/// [`ELECTION_ENV`].
///
/// Two mechanisms because they serve two callers. The flag mirrors
/// `argmax-baseline --index-map`, and those two subcommands exist to be
/// compared against each other, so an asymmetry between them is a thumb on the
/// scale — the same reasoning M104c applied to resolution and M109 to exposure.
/// The variable is for a harness that drives an already-fixed command line.
///
/// Whichever is used, the resolved path is **printed**. Rule 47 binds
/// environment variables into a hash record precisely because they are
/// invisible in the invocation, and an unprinted one is the input that makes a
/// frozen hash unreproducible later.
fn election_map_path(opts: &MergeOptions) -> Option<PathBuf> {
    if let Some(p) = &opts.index_map {
        return Some(p.clone());
    }
    let raw = std::env::var(ELECTION_ENV).ok()?;
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        eprintln!("{ELECTION_ENV} is set but empty; not writing an election map");
        return None;
    }
    Some(PathBuf::from(trimmed))
}

/// Write the pass-one winner field as a single-channel 16-bit TIFF.
///
/// **Grid.** The **plane** grid, which is *half* sensor resolution in each axis
/// ([`PlaneGeometry::from_active`] divides by two): one election per 2x2 CFA
/// quad, because the focus field the election is computed on lives there. It is
/// therefore the same size as a binned render and half the size of a
/// `--demosaic`/`--srgb` one — to overlay it on the latter, scale by two.
///
/// **Values.** The literal 0-based frame index into the input order, which
/// `raw_paths` sorts by filename, so it is capture order and `--limit N` keeps
/// `0..N-1`. The range is `0..frames-1`, far below the 16-bit ceiling, so
/// autoscale before looking at it. `u16::MAX` is the never-decided sentinel and
/// is refused here rather than written, since a map containing it would be
/// silently misread as a frame index near 65535.
///
/// **This is debug output and it does not touch the merged image.** It is a
/// read of state pass one has already finished computing, taken before pass two
/// starts, so the byte-frozen path is unaffected whether or not it runs.
///
/// What it is for: a blob in the render is not distinguishable from real scene
/// content by appearance, but it should be distinguishable by *provenance*.
/// Adjacent pixels electing different frames inherit placements that differ by
/// the alignment track's frame-to-frame jitter, so election boundaries are
/// where local geometric incoherence is predicted. Correlating this map's
/// discontinuities against blob boundaries is a joint statistic between the
/// output and the merge's internal state — which a single unstacked frame
/// cannot score at all, because it has no election map.
fn write_election_map(path: &Path, best: &[u16], geom: PlaneGeometry) -> Result<()> {
    ensure!(
        best.len() == geom.pixels(),
        "winner field is {} long but the plane grid is {}x{}",
        best.len(),
        geom.width,
        geom.height
    );
    ensure!(
        best.iter().all(|&i| i != u16::MAX),
        "some pixels were never decided; the election map would be meaningless"
    );
    image_out::write_gray16(path, geom.width as u32, geom.height as u32, best)?;
    let hi = best.iter().copied().max().unwrap_or(0);
    eprintln!(
        "election map    : wrote {} ({}x{} u16 plane grid, indices 0..{hi})",
        path.display(),
        geom.width,
        geom.height
    );
    eprintln!();
    Ok(())
}

/// The environment variable that asks for an n_eff map without a flag.
const NEFF_ENV: &str = "STREHL_DUMP_NEFF";

/// Env-var twin of `--photometric`, for A/B harnesses that cannot edit argv.
const PHOTOMETRIC_ENV: &str = "STREHL_PHOTOMETRIC";

/// What `strehl stack` does when nobody says. **`On` since V-TONE.**
///
/// Named, rather than left as a literal in the match arm of
/// [`resolve_photometric_mode`], for the reason [`DEFAULT_MERGE_BACKEND`] is
/// named: the previous arrangement is what let the switch registry declare
/// this default `auto` while the code returned `Off`, a disagreement that hid
/// a measured +1415 DN of recoverable background artifact for as long as it
/// took someone to read the resolving line rather than the documentation.
/// A default that has one greppable site can be checked by grepping it.
pub const DEFAULT_PHOTOMETRIC_MODE: PhotometricMode = PhotometricMode::On;

/// Where a resolved setting actually came from, so a banner can distinguish a
/// value the caller ASKED for from one they merely GOT.
///
/// This exists because the photometric banner printed `on (unconditional, as
/// asked)` on the branch where nothing asked: no flag, no environment variable,
/// just the compiled-in default. "As asked" is a claim about the CALLER, and
/// emitting it unconditionally makes the run's own record of itself false.
///
/// That matters more here than the wording suggests. A banner is the only
/// durable record of what produced an artifact, and this project has already
/// lost the provenance of a shipped gallery by trusting a log that recorded a
/// setting without recording who chose it. An argv records what the caller
/// SAID; only the run's own report can record what the program RESOLVED. The
/// two differ exactly when a default is doing the work, which is the case a
/// reader is least able to reconstruct later and most likely to get wrong --
/// the `--fix-ca` banner says `(gear matched; default on)` for this reason and
/// this type is that habit made reusable.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SettingSource {
    /// A command-line flag named it. The caller asked, in the loudest channel.
    Flag,
    /// The environment twin named it and no flag was given. Setting an
    /// environment variable is still ASKING -- it is a quieter channel, not an
    /// absent one -- so this counts as asked, and is named so the reader knows
    /// which channel to look in when the command line does not explain the run.
    Env,
    /// Nothing named it. This is the compiled-in product default, and it is the
    /// one branch on which "as asked" is a lie.
    Default,
}

impl SettingSource {
    /// Did the caller actually ask, in either channel?
    ///
    /// Sole purpose: gate the phrase "as asked" so it cannot be printed on
    /// [`SettingSource::Default`].
    pub fn asked(self) -> bool {
        !matches!(self, Self::Default)
    }

    /// How to say the provenance out loud, given the flag and environment
    /// variable that carry this setting.
    ///
    /// Routed through [`SettingSource::asked`] deliberately, so that the phrase
    /// "as asked" has exactly one guard in the codebase and cannot be restored
    /// to the default branch by editing a match arm.
    pub fn describe(self, flag: &str, env: &str) -> String {
        if !self.asked() {
            return "THE DEFAULT -- nothing asked for it".to_string();
        }
        match self {
            Self::Flag => format!("as asked, {flag}"),
            Self::Env => format!("as asked, {env}"),
            Self::Default => unreachable!("the default is not asked, and returned above"),
        }
    }
}

/// Fraction of the reference frame admitted as "low detail".
const PHOTOMETRIC_DETAIL_Q: f64 = 0.40;

/// Luma quantile a pixel must EXCEED to be admitted. Low detail alone is not
/// background — an unlit subject is smooth too, and admitting it put the
/// region's spread at 62% of its mean on `bee-3-cpl`; requiring brightness as
/// well took that to 20%.
const PHOTOMETRIC_LUMA_Q: f64 = 0.60;

/// Erosion radius, in plane pixels, applied to the low-detail region.
///
/// Defocus spills light across a scattered mask's long perimeter and the fit
/// reads the spill as a brightness change that is not there. On a
/// flux-conserving blur sweep whose true answer is exactly zero, M99 measured
/// 3.63% spurious gain raw against a registered 2x bar — 168x over — and
/// 0.0000% after eroding. The radius should exceed the largest defocus blur
/// the bracket contains.
const PHOTOMETRIC_ERODE_PX: usize = 16;

/// Below this many surviving pixels the fit is refused rather than attempted.
const PHOTOMETRIC_MIN_PX: usize = 1024;

/// Resolve the photometric mode from the flag and the environment.
///
/// Precedence: `--photometric MODE` wins, then [`PHOTOMETRIC_ENV`], then the
/// default — which is **`On`**. It was `Off` until V-TONE.
///
/// M122 returned KEEP-OFF on K2, its no-harm criterion. K2 is a
/// high-frequency energy ratio over whole windows: it has no spatial argument,
/// so it cannot tell an artifact edge from a subject edge. V-TONE partitioned
/// that same statistic by distance to the election-map discontinuities, with
/// thresholds and reading rule registered before the slopes were computed, and
/// the loss is not in the picture:
///
/// | partition | k | 95% CI |
/// | --- | --- | --- |
/// | SUBJECT, no seam | 0.9957 | [0.9888, 1.0022] |
/// | SEAM, far background | 0.6647 | [0.5431, 0.7899] |
///
/// Subject texture away from seams is the *most* textured partition in the
/// frame (hf0 280.8 DN against 127.3 at seams) and it loses 0.4%, with a CI
/// spanning 1.00. 85.7% of the removed laplacian energy lies in the seam set,
/// and the removed-energy map forms closed loops that are pixel-for-pixel the
/// election patch boundaries. What the correction deletes is level speckle,
/// written by an election that picks a near-random frame per pixel out of
/// frames whose levels span 23.5%.
///
/// **Two caveats travel with this and must not be dropped.** V-TONE's
/// rule-verbatim verdict is MIXED, not CONFIRMED: its gradient-matched placebo
/// read k = 0.9886 against a registered bar of 0.99, missing by 0.0014, so the
/// discriminator keeps ~1.1% residual sensitivity to gradient magnitude
/// against a 33% seam effect. The substance holds; the margin was not earned.
/// And `k_background` = 1.0287 [1.0021, 1.0622] is **unexplained** — the
/// correction *raises* high-frequency energy away from both subject and seams.
/// Nothing should be built on that region until it is understood.
///
/// **An unrecognised spelling is an error in either channel.** The form this
/// replaces read the environment as `!v.is_empty() && v != "0"`, so
/// `STREHL_PHOTOMETRIC=off` turned the correction ON — a value whose plain
/// meaning is the exact opposite of its effect. That mattered less while the
/// default was off; with the default on, `off` is the only way to ask for the
/// old pipeline, and it has to mean it.
/// It also reports WHICH CHANNEL supplied the value -- flag, environment, or
/// the compiled-in default -- because the banner has to be able to say whether
/// anybody actually asked. Returning the two together, from one read, is what
/// keeps the reported provenance honest: a second, independent read could
/// disagree with the value in use, and a provenance line that disagrees with
/// its own run is worse than none.
pub fn resolve_photometric_mode(flag: Option<&str>) -> Result<(PhotometricMode, SettingSource)> {
    if let Some(v) = flag {
        let mode =
            PhotometricMode::parse(v).with_context(|| format!("reading --photometric {v:?}"))?;
        return Ok((mode, SettingSource::Flag));
    }
    match std::env::var(PHOTOMETRIC_ENV) {
        Ok(v) if !v.trim().is_empty() => {
            let mode = PhotometricMode::parse(&v)
                .with_context(|| format!("reading {PHOTOMETRIC_ENV}={v:?}"))?;
            Ok((mode, SettingSource::Env))
        }
        // Unset, empty, or not valid UTF-8: the default, and nobody asked.
        _ => Ok((DEFAULT_PHOTOMETRIC_MODE, SettingSource::Default)),
    }
}

/// Resolve the coverage mode from the flag and the environment.
///
/// Precedence, and it is the same one `--photometric` uses: the flag wins, then
/// [`align_cmd::COVER_ENV`], then [`align_cmd::DEFAULT_COVER_MODE`]. The source
/// comes back with the value from the same read, so a banner cannot report a
/// channel that did not supply the mode in use.
///
/// The flag cannot spell the measurement control `0`/`off` even though the
/// environment can. That asymmetry is deliberate: leaving the plane uncovered
/// produces an image with invented edges, which is a thing to measure and not a
/// thing to render, and a command line is the channel a caller reaches for when
/// they want output they intend to keep.
pub fn resolve_cover_mode(flag: Option<&str>) -> Result<(align_cmd::CoverMode, SettingSource)> {
    if let Some(v) = flag {
        let mode = align_cmd::CoverMode::parse(v)
            .with_context(|| format!("reading {} {v:?}", align_cmd::COVER_FLAG))?;
        return Ok((mode, SettingSource::Flag));
    }
    if let Some(mode) = align_cmd::cover_mode_from_env()? {
        return Ok((mode, SettingSource::Env));
    }
    Ok((align_cmd::DEFAULT_COVER_MODE, SettingSource::Default))
}

/// Where to write the n_eff map, if anywhere: `--n-eff-map` wins, then
/// [`NEFF_ENV`]. Same precedence and same printing rule as
/// [`election_map_path`], so the two maps behave identically.
/// Default state of the veil envelope: off.
///
/// It stays off until the flatness gate has a 26-subject gallery sharpness
/// delta behind it. A merge-path change that alters which samples enter the
/// average is exactly the kind that looks like a win on the subject it was
/// aimed at and softens the library — which is how `57e4554` cost 6.6%.
const DEFAULT_VEIL_ON: bool = false;

/// Whether the veil envelope runs, from `STREHL_VEIL`. `0` or `off` disables it.
///
/// This used to carry the winner-focus ceiling as its magnitude. It no longer
/// does: eligibility is now the debiased peak prominence against the merge's
/// own significance gate (see [`Estimator::veil_w`]), which takes its cut from
/// `--gate` and has no free parameter for this variable to set. A leftover
/// numeric value is therefore accepted as "on" and **said so out loud**, rather
/// than being silently ignored — a run whose command line still names a ceiling
/// that no longer exists would otherwise be attributed to the wrong
/// configuration later.
fn veil_enabled() -> bool {
    match std::env::var("STREHL_VEIL") {
        Err(_) => DEFAULT_VEIL_ON,
        Ok(v) if v.trim().eq_ignore_ascii_case("off") => false,
        Ok(v) => match v.trim().parse::<f32>() {
            Ok(x) if x.is_finite() && x == 0.0 => false,
            Ok(x) if x.is_finite() && x > 0.0 => {
                if (x - 1.0).abs() > f32::EPSILON {
                    eprintln!(
                        "veil: STREHL_VEIL={x} is read as ON. The magnitude is no \
                         longer a focus ceiling -- eligibility is the peak \
                         prominence against the --gate cut -- so this number \
                         selects nothing."
                    );
                }
                true
            }
            _ => {
                eprintln!(
                    "STREHL_VEIL={v:?} is not a non-negative number; \
                     leaving the veil off"
                );
                DEFAULT_VEIL_ON
            }
        },
    }
}

/// Default significance margin for the veil envelope, in single-frame sigmas.
const DEFAULT_VEIL_MARGIN: f32 = 3.0;

/// How far above the gated mean the envelope must sit before it is believed,
/// from `STREHL_VEIL_MARGIN`, in units of the single-frame noise sigma.
fn veil_margin() -> f32 {
    match std::env::var("STREHL_VEIL_MARGIN") {
        Err(_) => DEFAULT_VEIL_MARGIN,
        Ok(v) => match v.trim().parse::<f32>() {
            Ok(x) if x.is_finite() && x >= 0.0 => x,
            _ => {
                eprintln!(
                    "STREHL_VEIL_MARGIN={v:?} is not a non-negative number; \
                     using the default {DEFAULT_VEIL_MARGIN}"
                );
                DEFAULT_VEIL_MARGIN
            }
        },
    }
}

/// Default luminance floor, as a fraction of the estimated backdrop level.
const DEFAULT_VEIL_LUMA_FLOOR: f32 = 0.5;

/// Fraction of the backdrop below which no pixel may be raised, from
/// `STREHL_VEIL_FLOOR`.
fn veil_luma_floor() -> f32 {
    match std::env::var("STREHL_VEIL_FLOOR") {
        Err(_) => DEFAULT_VEIL_LUMA_FLOOR,
        Ok(v) => match v.trim().parse::<f32>() {
            Ok(x) if x.is_finite() && (0.0..=1.0).contains(&x) => x,
            _ => {
                eprintln!(
                    "STREHL_VEIL_FLOOR={v:?} is not a fraction in [0,1]; \
                     using the default {DEFAULT_VEIL_LUMA_FLOOR}"
                );
                DEFAULT_VEIL_LUMA_FLOOR
            }
        },
    }
}

fn n_eff_map_path(opts: &MergeOptions) -> Option<PathBuf> {
    if let Some(p) = &opts.n_eff_map {
        return Some(p.clone());
    }
    let raw = std::env::var(NEFF_ENV).ok()?;
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        eprintln!("{NEFF_ENV} is set but empty; not writing an n_eff map");
        return None;
    }
    Some(PathBuf::from(trimmed))
}

/// Write the per-pixel `n_eff` field as a single-channel 16-bit TIFF.
///
/// **Grid.** The **plane** grid, identical to [`write_election_map`]'s: half
/// sensor resolution, one value per 2x2 CFA quad. The two maps are therefore
/// the same size and overlay pixel-for-pixel with no resampling, which is the
/// point — one says *which* frame won, this says *how many* frames the noise
/// gate could not separate from it.
///
/// **Values.** A literal frame count, starting at **1**: the winner is always
/// within tolerance of itself, so no decided pixel can read 0. The ceiling is
/// the u16 one, **65535**, which this refuses to saturate against — a value
/// outside `1..=frames` is rejected rather than written, because a clamped
/// count read as a real one would understate averaging exactly where averaging
/// was heaviest. In practice the range is `1..=frames_folded` and far below the
/// ceiling, so autoscale before looking at it.
///
/// **This is debug output and it does not touch the merged image.** It reads
/// state pass two has already finished computing.
///
/// What it is for: `n_eff` is the project's headline quality number and is
/// reported only as a scalar mean, yet the gate that reaches `n_eff = 3` spans
/// 0.7618 to 21.9934 across the corpus — a factor of 28.9 — so that mean is
/// averaging over structure nobody can currently see. It also tests a specific
/// hypothesis about the "waxy blob" artefact: that the gate admits frames on a
/// focus-measure test while validity actually requires PSF similarity, so in
/// smooth defocused regions it averages frames whose PSFs differ and produces
/// extra blur. That predicts n_eff high and near-constant inside a blob with a
/// jump at its boundary, which this map either shows or refutes.
fn write_n_eff_map(path: &Path, n_eff: &[u16], frames: u32, geom: PlaneGeometry) -> Result<()> {
    ensure!(
        n_eff.len() == geom.pixels(),
        "n_eff field is {} long but the plane grid is {}x{}",
        n_eff.len(),
        geom.width,
        geom.height
    );
    let hi = n_eff.iter().copied().max().unwrap_or(0);
    let lo = n_eff.iter().copied().min().unwrap_or(0);
    ensure!(
        lo >= 1,
        "some pixels averaged 0 frames; the n_eff map would be meaningless"
    );
    ensure!(
        u32::from(hi) <= frames,
        "n_eff reaches {hi} but only {frames} frames were folded; the field is not a frame count"
    );
    image_out::write_gray16(path, geom.width as u32, geom.height as u32, n_eff)?;
    let mean = n_eff.iter().map(|&v| f64::from(v)).sum::<f64>() / n_eff.len() as f64;
    eprintln!(
        "n_eff map       : wrote {} ({}x{} u16 plane grid, counts {lo}..{hi}, mean {mean:.3})",
        path.display(),
        geom.width,
        geom.height
    );
    eprintln!();
    Ok(())
}

/// Resolve [`strehl_core::merge::SOFT_GATE_ENV`] once, **before any frame is
/// decoded**, on whichever backend is about to run.
///
/// **SCOPE, because this is a reachability claim and those have cost this
/// project whole investigations** (`optics.rs:317` documented `compose` as
/// uncalled while two live call sites existed). This function makes the pyramid
/// backend **validate** the kernel name. It does **not** make the pyramid
/// backend *apply* the kernel: that is `BandMerge::enable_soft`, which is not
/// landed at the time of writing. So on the pyramid backend a correctly-spelled
/// `gaussian` currently exits 0 and renders the shipped selection, unchanged.
/// Grep `enable_soft` before believing otherwise -- if it has no call site in
/// `merge_cmd.rs`, this paragraph is still current.
///
/// This closes an asymmetry, not a parse bug. The kernel name was validated on
/// exactly one path -- `Estimator::new`, which `panic!`s -- and the pyramid
/// backend, which is the shipped default, never read the variable at all.
/// MEASURED on `coffee-bubbles -l 3 --srgb` against a binary built and pinned
/// from a `git archive` of pristine `ec96973d`. It must be a private pristine
/// build: this tree is shared by roughly a dozen lanes, and the same table run
/// against a binary built from the *working* tree reads `742A6331..` where
/// pristine `ec96973d` reads `C9A93201..`, so an arm compared against anything
/// but its own matched build measures other lanes' drift.
///
/// ```text
/// STREHL_SOFT_GATE   pyramid (SHIPS)            estimator --photometric off
/// unset              rc=0  C9A93201..           rc=0  BBF38DD4..
/// gaussian           rc=0  C9A93201..  SAME     rc=0  00D8BFE3..  differs
/// exponential        rc=0  C9A93201..  SAME     rc=0  F496B5A7..  differs
/// zzznope            rc=0  C9A93201..  SAME     rc=101 panic in 3.4 s
/// ```
///
/// The estimator column is the control: it moves, so the harness could see a
/// change if there were one, and the pyramid column's single hash is a real
/// zero rather than a blind comparator. A typo exited 0 and rendered normally
/// on the backend that ships -- the same failure `MergeBackend::parse` refuses
/// for the flag channel, because a flag that parses and does nothing is
/// indistinguishable from one that works.
///
/// Placed on the shared dispatch so **both** backends refuse the same value.
/// On the estimator that also converts an rc=101 panic into the ordinary rc=1
/// `anyhow` error every other bad setting produces, by arriving first; the
/// `panic!` stays where it is as a library-level invariant for direct API
/// callers who bypass the CLI. Like [`align_cmd::preflight_ca_profile`] this
/// asks the question once and throws the answer away, so the per-use re-read
/// contract on [`strehl_core::merge::active_kernel`] is untouched.
pub fn preflight_soft_kernel() -> Result<()> {
    strehl_core::merge::active_kernel()?;
    Ok(())
}

fn preflight_temporal_dispatch(
    backend: MergeBackend,
    value: Option<&str>,
    compiled: bool,
) -> Result<()> {
    match value {
        None | Some("off") => Ok(()),
        Some("on" | "shift") => {
            ensure!(
                compiled,
                "STREHL_TEMPORAL_ENERGY requires a temporal-energy feature build"
            );
            ensure!(
                backend == MergeBackend::Pyramid,
                "STREHL_TEMPORAL_ENERGY requires --merge pyramid; estimator is unsupported"
            );
            Ok(())
        }
        _ => bail!("invalid STREHL_TEMPORAL_ENERGY={value:?}; use off/on/shift"),
    }
}

/// Run the merge the options selected.
///
/// **The dispatch is the point.** Both merges are compiled and both are
/// reachable; which one ran is decided here, printed on stderr by the arm that
/// runs, and settable from one flag. Before this existed, `pyramid` was 1898
/// lines of compiled, tested, unreachable code and `blend-render` -- an example
/// binary that ships nothing -- was the only way to run it.
pub fn run(opts: &MergeOptions) -> Result<()> {
    #[cfg(feature = "research-lens-warp")]
    crate::lens_research::preflight(opts)?;
    #[cfg(not(feature = "research-lens-warp"))]
    ensure!(
        std::env::var_os("STREHL_RESEARCH_LENS_MAP").is_none(),
        "STREHL_RESEARCH_LENS_MAP requires a research-lens-warp feature build"
    );
    let temporal_request = match std::env::var("STREHL_TEMPORAL_ENERGY") {
        Ok(value) => Some(value),
        Err(std::env::VarError::NotPresent) => None,
        Err(error) => return Err(error).context("STREHL_TEMPORAL_ENERGY"),
    };
    preflight_temporal_dispatch(
        opts.backend,
        temporal_request.as_deref(),
        cfg!(feature = "temporal-energy"),
    )?;
    sensor_master::preflight(opts, &[])?;
    restore_from::ensure_it_acts(opts)?;
    if align_cmd::direct_cfa::preflight()? {
        ensure!(opts.backend == MergeBackend::Pyramid, "direct CFA requires --merge pyramid");
        ensure!(opts.region_recipe.is_none(), "direct CFA does not support source-region repair");
        eprintln!("EXPERIMENTAL direct original-CFA lattice gather; no photographic quality promotion");
    }

    if let Some(path) = &opts.region_recipe {
        ensure!(
            opts.backend == MergeBackend::Pyramid,
            "source-region repairs require --merge pyramid"
        );
        ensure!(
            opts.out.is_some(),
            "source-region repairs require an --out photograph"
        );
        region_repair::Repairs::load(Some(path))?;
    }
    if let Some(master) = &opts.linear_master {
        ensure!(
            opts.srgb && opts.demosaic,
            "a linear master requires --srgb and full-resolution output"
        );
        ensure!(
            opts.out.as_ref().is_some_and(|out| out != master),
            "a linear master needs a distinct --out TIFF"
        );
        ensure!(
            !master.exists(),
            "linear master already exists; choose a new path"
        );
    }
    #[cfg(feature = "native-direct-planes")]
    if align_cmd::local_placement::enabled()? {
        ensure!(
            opts.backend == MergeBackend::Pyramid,
            "local placement requires the pyramid consumer"
        );
    }
    #[cfg(not(feature = "native-direct-planes"))]
    ensure!(
        std::env::var_os("STREHL_LOCAL_PLACEMENT_FILE").is_none(),
        "local placement requires a build with native-direct-planes"
    );
    #[cfg(feature = "native-gpu-gather")]
    align_cmd::native_gpu_integration::gpu_gather_enabled()?;
    preflight_soft_kernel()?;
    preflight_cover_backend_support(opts.backend, opts.cover)?;
    if focus_evidence::mode()? != focus_evidence::Mode::Off {
        ensure!(
            opts.backend == MergeBackend::Pyramid,
            "focus evidence requires --merge pyramid"
        );
    }
    coarse_evidence::preflight(opts, opts.pyramid.bands)?;
    one_exposure::preflight(opts)?;
    match opts.backend {
        MergeBackend::Pyramid => run_pyramid(opts),
        MergeBackend::Estimator => run_estimator(opts),
    }
}

/// Refuse Crop on a backend that would still merge the uncovered full plane.
///
/// The estimator and pyramid are independent pipelines. M130 restricts the
/// pyramid's analysis domain before any coefficient is weighted; the estimator
/// still builds its guide, statistics, elections and accumulators over the full
/// plane. Letting that backend reach the old writer-time crop would present two
/// different operations under one flag, so it is refused before a frame is
/// decoded instead.
fn preflight_cover_backend_support(
    backend: MergeBackend,
    cover: align_cmd::CoverMode,
) -> Result<()> {
    if backend == MergeBackend::Estimator && cover == align_cmd::CoverMode::Crop {
        bail!(
            "REFUSING TO RENDER: --cover crop is not implemented by the estimator backend.\n\
             \n\
             Crop must be the analysis, weighting, accumulation and collapse domain, not a \
             window applied after a full-plane merge. The pyramid backend has that compact \
             domain; the estimator's independent guide/statistics/election path does not.\n\
             \n\
             Nothing was rendered. Either:\n\
             \x20 - run --merge pyramid --cover crop, or\n\
             \x20 - use --cover scale with --merge estimator."
        );
    }
    Ok(())
}

/// Refuse to run a backend that would silently drop a configured defect
/// correction.
///
/// # The seam this guards
///
/// `strehl-cli` has **two independent frame loaders**: [`load_frame`], which
/// the pyramid merge uses, and `field_for`/`Scratch`, which the estimator uses.
/// The defect correction was added to the first. It is therefore *absent* from
/// the second, and absent silently — the estimator would print the same
/// "defect map" banner, decode the same frames, and produce an uncorrected
/// render.
///
/// **This is a guard over the seam, not a fix of it.** The seam is
/// architectural and the next per-frame correction anyone adds will hit it too;
/// it is recorded as a finding in its own right in
/// `docs/research/BUILD-DEFECT.md` §6.2.2. What this function buys is that the
/// failure is loud.
///
/// # Why here
///
/// A configured-but-unapplied correction is the precise failure this project
/// exists to catch, so it must not be reachable, and the refusal must not be
/// mistakable for a warning: it returns `Err` and the process exits non-zero.
/// It fires **before any frame is decoded**, because a refusal that surfaced
/// after 53.4 s of decoding reads as a slow arm in a matrix rather than as a
/// configuration error.
///
/// # Why it takes the backend rather than the options
///
/// So that the *supporting* backend is inside the function's domain and can be
/// asserted on. A refusal tested only in the arm where it fires is a refusal
/// with no negative control: it cannot distinguish "refuses when the correction
/// would be dropped" from "refuses always". Passing `Pyramid` here must return
/// `Ok` with a map configured, and that is a `#[test]`.
fn preflight_defect_backend_support(backend: MergeBackend) -> Result<()> {
    if backend != MergeBackend::Estimator {
        return Ok(());
    }
    let req = crate::stack::defect_request_from_env()?;
    if !req.wants_correction() {
        return Ok(());
    }
    let (correction, _) = crate::stack::defect_arms_from_env()?;
    if correction.is_noop() {
        return Ok(());
    }
    let source = match &req {
        crate::stack::DefectRequest::Sidecar(p) => format!("STREHL_DEFECT_MAP={}", p.display()),
        _ => "the map embedded in this build".to_string(),
    };
    bail!(
        "REFUSING TO RENDER: the sensor defect correction was NOT applied.\n\
         \n\
         A correction is configured ({source}, arms `{correction}`), but the \
         `estimator` merge backend does not apply it. The estimator loads frames \
         through a different path from the one the correction is wired into, so \
         this render would silently contain the uncorrected dust.\n\
         \n\
         This is an error, not a warning; nothing was rendered. Either:\n\
         \x20 - run the `pyramid` backend, which applies the correction, or\n\
         \x20 - set STREHL_DEFECT=off to render without it deliberately."
    )
}

fn run_estimator(opts: &MergeOptions) -> Result<()> {
    // Same reason as the --n-eff-map refusal below: fail on configuration
    // before a frame is read. An invalid STREHL_FIX_CA otherwise surfaces only
    // after the first decode (53.4 s), which reads as a slow arm in a matrix.
    align_cmd::preflight_ca_profile()?;
    preflight_defect_backend_support(opts.backend)?;
    ensure!(
        !colour_carry::requested()? && !optical_restore::requested()?,
        "{} and {} are implemented on the pyramid merge only",
        colour_carry::ENV,
        optical_restore::ENV
    );
    ensure!(
        !axial_colour::requested()?,
        "{}=on is implemented for the pyramid merge (the default) only, not --merge estimator",
        axial_colour::ENV
    );
    ensure!(
        !depth_guide::requested()?,
        "{}=depth is a pyramid-merge mode; the estimator backend cannot use it",
        depth_guide::ENV
    );
    ensure!(!opts.gates.is_empty(), "at least one --gate is required");
    ensure!(
        opts.gates.iter().all(|g| g.is_finite() && *g >= 0.0),
        "gate thresholds must be finite and non-negative"
    );
    // n_eff is per-gate, so with several gates the map would silently be
    // gate[0]'s. Refused here, before a frame is read, for the same reason
    // --out refuses: a debug map labelled with the wrong gate is worse than no
    // map, because it looks like evidence.
    if n_eff_map_path(opts).is_some() {
        ensure!(
            opts.gates.len() == 1,
            "--n-eff-map writes one map but {} gates were given; n_eff is per-gate, so pick one",
            opts.gates.len()
        );
    }
    if opts.out.is_some() {
        ensure!(
            opts.gates.len() == 1,
            "--out writes one image, but {} gates were given; pick one",
            opts.gates.len()
        );
    }
    // Exposure is validated *here*, before a frame is read, because a refusal
    // must cost nothing. It is a viewing control and the linear output is the
    // measurement output, so asking for it without --srgb is an error and not
    // something to quietly drop: a user who believes they brightened the
    // measurement file and did not has no way to find out.
    let exposure = Exposure::resolve(opts.srgb, opts.exposure, opts.auto_exposure)?;

    // ---- the plugin seam ---------------------------------------------------
    //
    // Resolved here: after the cheap validations, before a frame is read.
    // Registration CALIBRATES -- twelve 512x512 noise planes per operator --
    // so it is a measurement and costs about half a second for the reference
    // set. That is why it is behind `is_some()`: the default path never
    // constructs a registry, never draws a seed, and pays nothing. It is also
    // why the byte-freezes are safe. The default keeps the compiled-in
    // FOCUS_NOISE_SD, which is what they were baselined against.
    //
    // --stats is refused rather than ignored: `compute_with_fine` computes the
    // selection field and a second fine-radius field from ONE gradient pass,
    // and that pass is Tenengrad's. Running it under --focus would elect on
    // the shipped operator while the banner named a different one, which is
    // precisely the "flag accepted and silently ignored" failure this seam
    // exists to remove.
    let focus_registry = match &opts.focus {
        Some(_) => Some(crate::focus_plugin::reference_registry()?),
        None => None,
    };
    let focus_op = match (&opts.focus, &focus_registry) {
        (Some(name), Some(reg)) => {
            ensure!(
                !opts.stats,
                "--focus {name} cannot be combined with --stats: through-focus statistics share \
                 one gradient pass with the selection field, and that pass is the shipped \
                 operator's. Refused rather than ignored -- the alternative is a run that \
                 reports one operator and elects with another."
            );
            ensure!(
                edge_aware_arm() != EdgeArm::Layer,
                "--focus {name} cannot be combined with {EDGE_AWARE_ENV}=layer: the layered \
                 support path elects through a Tenengrad-specific entry point that takes no \
                 operator. Use the default acuity arm or {EDGE_AWARE_ENV}=0."
            );
            let entry = crate::focus_plugin::resolve(reg, name)?;
            let cal = entry.calibration();
            eprintln!(
                "focus operator  : {} (contributed, via strehl-plugin)",
                entry.id()
            );
            eprintln!(
                "  noise sd      : {:.7e} MEASURED by the host at registration \
                 ({} seeds, rel sem {:.3}%), k = {:.4} vs the compiled-in {:.6}",
                cal.response_sd(),
                cal.seeds(),
                100.0 * cal.relative_sem(),
                cal.k_against_host_constant(),
                strehl_core::merge::FOCUS_NOISE_SD,
            );
            eprintln!(
                "  gate           : --gate T means T*sqrt(2)*{:.7e} in THIS operator's response \
                 units, not the shipped one's. Fact 631: the two are not related by rescaling \
                 -- operators disagree about the winner on up to 71.5% of pixels at a matched \
                 gate, so a k-corrected gate does NOT reproduce the other operator's decisions.",
                cal.response_sd()
            );
            Some(entry)
        }
        _ => None,
    };

    let paths = crate::raw_paths(&opts.dir, opts.limit)?;
    let paths = only_frame(paths);
    crate::sony_focus_cmd::print_preflight(&paths);
    ensure!(
        paths.len() < u16::MAX as usize,
        "{} frames exceeds the u16 winner-index range",
        paths.len()
    );
    let input_bytes: u64 = paths
        .iter()
        .filter_map(|p| std::fs::metadata(p).ok().map(|m| m.len()))
        .sum();

    let t_prologue = Instant::now();
    let first = strehl_raw::decode(&paths[0]).context("decoding the first frame")?;
    let prologue_secs = t_prologue.elapsed().as_secs_f64();
    let geom = first.geometry();
    let levels = first.levels;
    let camera = first.camera.clone();
    let iso = first.iso;
    let wb = first.wb_gains();
    // The camera's own characterisation, carried through the merge unused and
    // consumed only by the output path. `None` for a body `rawler` has no
    // entry for, which the writer reports rather than papers over.
    let xyz_to_cam = first.xyz_to_cam_rgb_with_source();
    let frame_bytes = first.allocated_bytes();
    let active = first.active;
    drop(first);

    let noise = calibrated_noise(profile::noise_model_for(&camera, iso, levels), &paths);
    let noise = crate::filled_sites::attach(noise, &camera, active)?;
    let middle = (paths.len() / 2) as u16;

    for (label, roi) in [
        ("--flat-roi", opts.flat_roi),
        ("--detail-roi", opts.detail_roi),
    ] {
        if let Some(roi) = roi {
            ensure!(
                roi.x + roi.width <= geom.width && roi.y + roi.height <= geom.height,
                "{label} {},{},{},{} does not fit inside the {}x{} plane",
                roi.x,
                roi.y,
                roi.width,
                roi.height,
                geom.width,
                geom.height
            );
        }
    }

    let roi_bytes = match (opts.flat_roi, opts.detail_roi) {
        (Some(flat), Some(detail)) => {
            let flat_px = flat.width * flat.height;
            let detail_px = detail.width * detail.height;
            // One f32 value plus a conservative byte for `Vec<bool>` per
            // captured pixel, and one temporary f32 extraction buffer.
            5 * (flat_px + detail_px) + 4 * flat_px.max(detail_px)
        }
        _ => 0,
    };
    let plan = Plan::new(
        paths.len(),
        geom,
        frame_bytes,
        opts.gates.len(),
        if opts.stats {
            1 + usize::from(opts.stats_placebo)
        } else {
            0
        },
        roi_bytes,
    );

    // The placebo permutation. Fixed, auditable and reproducible.
    //
    // NOT a rotation. `k -> (k + n/3) mod n` was the first draft and it is an
    // isometry of the index line, so adjacency survives and the placebo returned
    // exactly 1.0000x of the real reading -- a null that had silently become a
    // copy of its own subject. A seeded shuffle is the fix; the core test
    // `shuffle_destroys_adjacency_which_a_rotation_does_not` holds the line.
    let perm: Vec<u16> = shuffled_indices(paths.len(), PLACEBO_SEED);

    eprintln!("{}", merge_banner(MergeBackend::Estimator));
    eprintln!("camera          : {camera}");
    eprintln!("lateral CA      : {}", ca_status_line(&paths[0]));
    eprintln!(
        "iso             : {}",
        iso.map(|v| format!("{v:.0}")).unwrap_or("UNKNOWN".into())
    );
    eprintln!(
        "levels          : black {}, white {}",
        levels.black, levels.white
    );
    eprintln!("{}", provenance_line(&noise));

    eprintln!(
        "regulariser     : {REGULARISER_WIDTH}x{REGULARISER_WIDTH} box on the focus field \
         (fact 84: -35% absolute error; fact 86: width 3 is WORSE than none)"
    );
    // The scale the gate is ACTUALLY denominated in on this run. Printing the
    // compiled-in constant unconditionally would have been a provenance line
    // that disagrees with the run, which this file elsewhere calls worse than
    // no provenance line at all -- and under --focus it would be wrong by up
    // to 6.6x.
    match focus_op {
        None => eprintln!(
            "focus noise sd  : {FOCUS_NOISE_SD:.6} on the regularised field, MEASURED in-crate \
             (facts 310-313)"
        ),
        Some(op) => eprintln!(
            "focus noise sd  : {:.6} on the regularised field, MEASURED by the host for \
             `{}` at registration (NOT the compiled-in {FOCUS_NOISE_SD:.6})",
            op.calibration().response_sd(),
            op.id()
        ),
    }
    eprintln!(
        "gates           : {}  (UNCALIBRATED -- question 90; target is fact 212's nwide = 3)",
        opts.gates
            .iter()
            .map(|g| format!("{g:.2}"))
            .collect::<Vec<_>>()
            .join(", ")
    );
    eprintln!(
        "planes          : {} x {} per CFA plane",
        geom.width, geom.height
    );
    eprintln!(
        "frames          : {} from {}",
        paths.len(),
        opts.dir.display()
    );
    eprintln!("{}", plan.describe());

    // ---- alignment --------------------------------------------------------
    //
    // Solved (or loaded) before either pass, because both passes must see the
    // same geometry. M86 fact: every bracket in this corpus drifts far past
    // T_usable, so this is on by default; `STREHL_ALIGN=0` turns it off.
    cover_mode_line(opts);
    let t_align = Instant::now();
    let alignment = alignment_for(&opts.dir, &paths, opts.resampler)?;
    let alignment = alignment.map(|(m, how)| {
        let (m, fit) = align_cmd::cover_or_explain(m, opts.cover);
        (m, how, fit)
    });
    match &alignment {
        Some((map, how, fit)) => {
            let p = map.provenance();
            eprintln!(
                "alignment      : ON ({how}), reference frame {}, {} placed / {} refused",
                p.reference,
                map.placed_count(),
                map.refused_count()
            );
            if p.strategy.contains("zoom-only null") {
                eprintln!(
                    "  *** ZOOM-ONLY NULL CONTROL: relative registration has been DISCARDED. \
                     This render pays the resampling cost and has the aligned field of view \
                     but is NOT aligned. It exists to be compared against. ***"
                );
            }
            eprintln!(
                "  held-out err  : {}   cycle floor: {}",
                p.heldout_px
                    .map(|e| format!("{e:.3} px"))
                    .unwrap_or("NOT MEASURED".into()),
                p.cycle_floor_px
                    .map(|f| format!("{f:.3} px"))
                    .unwrap_or("NOT MEASURED".into()),
            );
            eprintln!(
                "  resampler     : {:?}   solve took {:.1} s",
                map.resampler(),
                t_align.elapsed().as_secs_f64()
            );
            match fit {
                // The crop arm deliberately shares no phrase with the scale
                // arm below. Around thirty harnesses in `experiments/` regex
                // `field of view scaled to ([0-9.]+)` out of this line and
                // divide by it to compare spectra at matched sensor bandwidth;
                // a crop render has no such factor, and a line they could
                // half-match would feed them a correction that does not apply.
                align_cmd::CoverFit::Cropped { .. } => bail!(
                    "internal error: estimator Crop passed the pre-decode backend refusal; \
                     refusing a late-cropped full-plane merge"
                ),
                align_cmd::CoverFit::Scaled(k) if *k >= 0.999_999 => {
                    eprintln!("  coverage      : every frame covers the whole grid; no crop needed")
                }
                align_cmd::CoverFit::Scaled(k) => eprintln!(
                    "  coverage      : field of view scaled to {:.4} so that EVERY frame covers \
                     every pixel ({:.1}% of width dropped, then upsampled to keep the output \
                     dimensions). Without this the render is part black.",
                    k,
                    100.0 * (1.0 - k)
                ),
                align_cmd::CoverFit::Uncovered => eprintln!(
                    "  coverage      : WARNING -- could not fit a fully covered grid; the render \
                     may contain black regions where no frame reaches."
                ),
            }
            if p.heldout_px.is_none() {
                eprintln!(
                    "  WARNING       : this solve could not certify itself. The held-out \
                     protocol needs long-span edges (M10: span >= 40, >= 12 surviving) and \
                     this stack's edge set did not supply them, so the registration below \
                     is UNVERIFIED. Run `strehl align` with a richer span set to get a \
                     sidecar that carries an error bar."
                );
            }
            if let Some(e) = p.heldout_px
                && e > 4.0
            {
                eprintln!(
                    "  NOTE          : {e:.3} px is above M86's T_usable of 4.0 px -- a large \
                     improvement on no registration, but not a precise solve."
                );
            }
            if p.heldout_px.is_some() {
                // Printed whenever a solve certifies itself, INCLUDING when the
                // number looks good. M97 fact 1295: the held-out score is a
                // *pairwise* residual, so it is blind to a gain shared by every
                // edge -- an 11.56 px E* coexisted with only 54.3% of the drift
                // being applied. A small E* is the case where this caveat
                // matters most, because it is the one that reads as success.
                eprintln!(
                    "  CAVEAT        : the held-out score is a pairwise residual and cannot \
                     detect a scale error common to every edge, so it bounds relative \
                     placement, not absolute magnification (M97, fact 1295)."
                );
            }
        }
        None => eprintln!(
            "alignment      : OFF -- frames are combined unregistered. M86 measured \
             232.7 px of drift on bee-3-cpl; expect softness that grows with radius."
        ),
    }
    eprintln!();

    let live = AtomicUsize::new(0);
    let peak_live = AtomicUsize::new(0);
    let warps = alignment.as_ref().map(|(m, _, _)| m);
    let ctx = Ctx {
        geom,
        levels,
        noise: &noise,
        live: &live,
        peak_live: &peak_live,
        warps,
        // Pass one runs UNCORRECTED: the gains are fitted from flux this pass
        // accumulates, so they cannot exist yet. That costs nothing, because
        // the correction is election-neutral by construction (M99 §13.2) --
        // the focus response is exactly invariant under it -- so a winner
        // elected on uncorrected data is the same winner.
        photometric: None,
        // Only `auto` needs a drift reading, and it needs it from every frame
        // pass one decodes. Pass two re-uses this Ctx with the field left as
        // it is, but pass two never reads `scratch.drift_level`, so the
        // reading is taken once per frame and not twice.
        measure_drift: opts.photometric == PhotometricMode::Auto,
        support: None,
        scale: None,
        guide_radius: None,
        // Pass zero -- the depth guide -- deliberately keeps the SHIPPED
        // operator even under --focus. The guide is not the election: it
        // solves a per-pixel selection RADIUS from a deliberately narrow
        // window, and that solve was calibrated against Tenengrad's response.
        // Substituting an operator whose scale is 6.6x different would move
        // the radius map for reasons that have nothing to do with the
        // contributed measure. `ctx_guide` below therefore inherits this
        // `None` and cannot pick the operator up by accident.
        focus_op: None,
    };

    // ---- pass zero: the depth guide, and the adaptive radius it solves -----
    //
    // Skipped only when explicitly switched off for an A/B arm.
    let mut acuity: Option<edgeaware::SelectionScale> = None;
    // The veil USED to gate on the veto's prominence field. It no longer does:
    // that gate was borrowed from `--gate`, which states when averaging is safe
    // and carries no information about veiling, and it inverted on the first
    // out-of-sample subject it met (BUILD-HALO.md sec 32). The veil now gates on
    // election incoherence, which is derived from the image's own distribution.
    // The prominence field survives here only as a printed diagnostic.
    let layer_support: Option<LayerSupport> = if edge_aware_arm() != EdgeArm::Off {
        let t0 = Instant::now();
        let ctx_guide = Ctx {
            guide_radius: Some(GUIDE_RADIUS),
            measure_drift: false,
            ..ctx
        };
        // Mode statistics are folded unconditionally now: the same accumulator
        // that answers "is this pixel bimodal" is the one mandate (B) gates on,
        // and folding it only when a dump was requested made the detector
        // something you had to opt into to find out whether you needed it.
        let (guide, guide_resp, modes, gt) =
            guide_winner_field(&paths, &plan, &ctx_guide, geom, true)?;
        let tau = edge_tau(&guide);
        eprintln!("--- pass zero: depth guide for the edge-aware election (MEASURED) ---");
        eprintln!("guide radius    : {GUIDE_RADIUS} px box on |grad|, elected NARROW on purpose");
        eprintln!(
            "depth tolerance : tau = {tau:.1} frames{}",
            if std::env::var(EDGE_TAU_ENV).is_ok() {
                "  (from the environment)"
            } else {
                "  (an eighth of this bracket's own robust winner span)"
            }
        );

        if edge_aware_arm() != EdgeArm::Off {
            // The veto. `peak_excess` is the prominence of a separated secondary
            // peak in the pixel's own through-focus curve, already folded on the
            // NARROW guide field during the pass above at no extra decode, and
            // already debiased: the maximum of n noisy responses stands above
            // the truth by ~sd*sqrt(2 ln n) even with no peak at all, which at
            // 299 frames is 3.4 sd of pure artefact. Subtracting that makes zero
            // mean "no resolvable peak".
            //
            // Consumed as proof of ABSENCE, which is the only direction a
            // prominence upper bound supports. Gating *on* it read 45.62% of the
            // plane including empty sky; refusing to collapse where it proves
            // there is no second layer is the same statistic used the way it can
            // be trusted.
            //
            // The cut is the merge's own significance gate rather than a new
            // constant: a secondary peak counts as resolvable at exactly the
            // confidence every other noise-model decision in this engine
            // requires.
            let excess = modes
                .as_ref()
                .map(edgeaware::BimodalStats::peak_excess)
                .unwrap_or_else(|| vec![f32::INFINITY; geom.pixels()]);
            let cut = opts.gates.iter().copied().fold(f32::INFINITY, f32::min);
            {
                // Retained as a DIAGNOSTIC, not as a gate. This distribution is
                // the evidence for BUILD-HALO.md sec 32: `first_mode_z`'s median
                // is 2.97 on `flower-bud` but exactly 4.00 on `coffee-bean`, so
                // a fixed 4.0 cut admits most of one image and the COMPLEMENT of
                // the target population in the other. Printing the quantiles is
                // what made that visible; a single "admitted %" could not have,
                // and reasoning about the scale of a quantity instead of
                // measuring it is how a gate ends up either inert or universal.
                let mut v = modes
                    .as_ref()
                    .map(edgeaware::BimodalStats::first_mode_z)
                    .unwrap_or_default();
                v.sort_unstable_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
                let q = |f: f64| v[(((v.len() - 1) as f64) * f).round() as usize];
                eprintln!(
                    "peak significance: p10 {:.2} p25 {:.2} p50 {:.2} p75 {:.2} p90 {:.2} \
                     p99 {:.2} max {:.2} sigma  (diagnostic; the veil does NOT gate on this)",
                    q(0.10),
                    q(0.25),
                    q(0.50),
                    q(0.75),
                    q(0.90),
                    q(0.99),
                    q(1.0)
                );
            }
            let may: Vec<bool> = excess.iter().map(|&e| e > cut).collect();
            let admitted = may.iter().filter(|&&m| m).count();
            eprintln!(
                "collapse veto   : a resolvable second layer at gate {cut:.1} sigma. \
                 {admitted} px admitted ({:.2}% of plane); the rest keep the shipped window \
                 because there is provably nothing there for a narrow window to separate",
                100.0 * admitted as f64 / geom.pixels() as f64
            );
            let mut scale = edgeaware::SelectionScale::from_silhouettes(&guide, &may, geom, tau);
            let shrink = acuity_shrink();
            if shrink {
                scale.tighten_by_acuity(&excess, ACUITY_MARGIN);
            }
            let hist = scale.histogram();
            if shrink {
                eprintln!(
                    "radius rule     : min(r_noise, r_geom). r_geom is distance to the nearest \
                     depth step; r_noise is the smallest radius whose noise floor still resolves \
                     this pixel's own peak, margin {ACUITY_MARGIN:.1} sigma against \
                     FOCUS_NOISE_SD scaled from radius {}",
                    strehl_core::focus::WINDOW_RADIUS
                );
            } else {
                eprintln!(
                    "radius rule     : distance to the nearest depth step, capped at the shipped \
                     {} px. NO noise-driven shrink ({ACUITY_ENV}=0)",
                    strehl_core::focus::WINDOW_RADIUS
                );
            }
            eprintln!(
                "  by radius     : {}",
                hist.iter()
                    .enumerate()
                    .map(|(l, n)| format!(
                        "r{} {:.2}%",
                        edgeaware::LEVEL_RADII[l],
                        100.0 * *n as f64 / geom.pixels() as f64
                    ))
                    .collect::<Vec<_>>()
                    .join("  ")
            );
            eprintln!(
                "  mean radius   : {:.2} px  (shipped is a flat {} px)",
                scale
                    .levels()
                    .iter()
                    .map(|&l| edgeaware::LEVEL_RADII[l as usize] as f64)
                    .sum::<f64>()
                    / geom.pixels() as f64,
                strehl_core::focus::WINDOW_RADIUS
            );
            eprintln!(
                "regulariser     : guided by each frame's OWN luma at sigma_s = {REGULARISER_RADIUS} \
                 px, replacing the radius-{REGULARISER_RADIUS} box"
            );
            eprintln!(
                "wall clock      : {:.3} s  (decode {:.1} s, work {:.1} s summed across workers)",
                t0.elapsed().as_secs_f64(),
                gt.decode,
                gt.work
            );
            eprintln!();
            if let Some(dir) = bimodal_dump() {
                if let Some(m) = modes.as_ref() {
                    report_bimodality_scaled(m, &scale, &guide, geom, &dir)?;
                }
            }
            acuity = Some(scale);
            None
        } else {
            let conf = edge_conf();
            let radii = [strehl_core::focus::WINDOW_RADIUS, REGULARISER_RADIUS];
            let support = LayerSupport::from_guide(&guide, &guide_resp, geom, tau, conf, &radii);
            let hist = support.histogram();
            eprintln!(
                "confidence veto : {conf:.1}x the {:.0}th-percentile guide response, so ground with \
                 no sharp content in reach is left alone",
                100.0 * f64::from(edgeaware::FLOOR_Q)
            );
            eprintln!(
                "support masked  : {} of the plane elects on its own depth layer only, at the \
                 UNCHANGED {} px radius",
                format_args!("{:.2}%", 100.0 * support.treated_fraction()),
                strehl_core::focus::WINDOW_RADIUS
            );
            eprintln!(
                "  by layer      : {}",
                hist.iter()
                    .enumerate()
                    .map(|(l, n)| format!("L{l} {:.2}%", 100.0 * *n as f64 / geom.pixels() as f64))
                    .collect::<Vec<_>>()
                    .join("  ")
            );
            eprintln!(
                "wall clock      : {:.3} s  (decode {:.1} s, work {:.1} s summed across workers)",
                t0.elapsed().as_secs_f64(),
                gt.decode,
                gt.work
            );
            eprintln!();
            if let (Some(m), Some(dir)) = (modes.as_ref(), bimodal_dump()) {
                report_bimodality(m, &support, &guide, geom, &dir)?;
            }
            (!support.is_empty()).then_some(support)
        }
    } else {
        None
    };
    // Pass two is the election, and this is where the contributed operator
    // enters. Both `compute` and `compute_scaled` have a `_with_measure`
    // sibling that `Ctx::field_for` dispatches to when this is `Some`.
    let ctx = Ctx {
        support: layer_support.as_ref(),
        scale: acuity.as_ref(),
        focus_op,
        ..ctx
    };

    // A refused frame is dropped, not merged unregistered. Counted once here so
    // every pass agrees on the denominator; skipping is done per pass via
    // `Ctx::is_refused`.
    let refused: Vec<u16> = (0..paths.len() as u16)
        .filter(|i| ctx.is_refused(*i))
        .collect();
    let expected = paths.len() - refused.len();
    if !refused.is_empty() {
        let shown: Vec<String> = refused.iter().take(8).map(|i| i.to_string()).collect();
        eprintln!(
            "alignment      : DROPPING {} of {} frames the solve could not place: {}{}",
            refused.len(),
            paths.len(),
            shown.join(", "),
            if refused.len() > shown.len() {
                format!(", +{} more", refused.len() - shown.len())
            } else {
                String::new()
            }
        );
        eprintln!(
            "                 Their geometry is unknown, so merging them would put \
             mis-registered frames into the election."
        );
        eprintln!();
    }
    ensure!(
        expected > 0,
        "the alignment solve refused all {} frames; there is nothing to merge",
        paths.len()
    );

    // ---- the fixed photometric region -------------------------------------
    //
    // Built ONCE, from the reference frame, and then held fixed. A region
    // re-chosen per frame slides across the scene as magnification breathes
    // and re-acquires the exact confound the correction exists to remove.
    //
    // Whole-frame flux is the wrong corrector. M99 §7.3 measured whole-frame
    // and background ladders 7.1% and 5.5% apart on the two auto-exposure
    // decks -- the AE meter holds TOTAL flux roughly constant while defocus
    // moves light between the sharp core and the smooth surround -- and
    // correcting with the whole-frame ladder left 44% and 42% of the defect
    // standing. M28 §6's "mean over all pixels" rule is right about the
    // STATISTIC (a mean, never a median: M99 measured 368x between them) and
    // wrong about the region on an AE deck. Its real warning was against a
    // *subject-centred* region; this one is deliberately subject-avoiding.
    //
    // Then eroded, because the threshold mask is scattered and its perimeter
    // is long: defocus spills light across that perimeter and the estimator
    // reads the spill as a brightness change that is not there. M99 measured
    // 3.63% spurious gain on a flux-conserving blur sweep whose true answer is
    // zero, against a 2x bar -- 168x over. Erosion takes it to 0.0000%.
    let photometric_mode = opts.photometric;
    let photometric_source = opts.photometric_source;
    // `auto` has to build the region and fold the flux as if the correction
    // were on, because the drift it decides on cannot be known until pass one
    // has read every frame. If it then declines, the map is dropped and pass
    // two runs the uncorrected path -- byte-identically, which M125 proves by
    // hash rather than by argument.
    let photometric_wanted = matches!(
        photometric_mode,
        PhotometricMode::On | PhotometricMode::Auto
    );
    let mut auto_abstention: Option<photometric::AutoAbstention> = None;
    let photometric_region = if photometric_wanted {
        let mut t = Timings::default();
        let mut scratch = Scratch::new_with_warp(geom, false, warps.is_some());
        let frame = ctx.field_for(&paths[middle as usize], middle, &mut scratch, &mut t)?;
        ctx.release(frame);
        let mut raw = vec![false; geom.pixels()];
        let picked = photometric::low_detail_mask(
            &scratch.reg,
            &scratch.luma,
            PHOTOMETRIC_DETAIL_Q,
            PHOTOMETRIC_LUMA_Q,
            &mut raw,
        );
        let mut mask = vec![false; geom.pixels()];
        let kept = photometric::erode_mask(&raw, geom.width, PHOTOMETRIC_ERODE_PX, &mut mask);
        eprintln!("--- photometric normalisation (M99, ON BY DEFAULT since V-TONE) ---");
        eprintln!(
            "mode            : {} ({})",
            match photometric_mode {
                PhotometricMode::On => "on, unconditional",
                PhotometricMode::Auto => "auto, decides after pass one from this stack's drift",
                PhotometricMode::Off => unreachable!("off does not build a region"),
            },
            photometric_source.describe("--photometric", PHOTOMETRIC_ENV),
        );
        eprintln!(
            "region          : {picked} px low-detail on frame {middle}, {kept} px after \
             eroding {PHOTOMETRIC_ERODE_PX} px ({:.1}% kept)",
            100.0 * kept as f64 / picked.max(1) as f64
        );
        if kept < PHOTOMETRIC_MIN_PX {
            // U3. Under an explicit `on` this stays a hard error: the caller
            // asked for a correction that cannot be fitted, and quietly not
            // doing it would be the silent no-op this milestone exists to
            // remove. Under `auto` the caller asked for a DECISION, and "this
            // scene has no background" is a legitimate answer to that question
            // -- so it abstains, says why, and still renders. M122 measured
            // this hard exit on 112MSDCF (886 px) and coffee-bubbles (442 px).
            let why = photometric::AutoAbstention::RegionTooSmall {
                kept,
                minimum: PHOTOMETRIC_MIN_PX,
            };
            ensure!(
                photometric_mode != PhotometricMode::On,
                "{why}. Re-run without --photometric, or with --photometric auto, rather than \
                 fitting on a sliver."
            );
            eprintln!("AUTO: ABSTAINED  {why}");
            eprintln!(
                "                  falling back to the default (off) LOUDLY, not silently. \
                 The render continues and is byte-identical to --photometric off."
            );
            eprintln!();
            auto_abstention = Some(why);
            None
        } else {
            Some(mask)
        }
    } else {
        None
    };

    // ---- pass one: regularised winner field -------------------------------
    let t1 = Instant::now();
    let p1 = paths
        .par_chunks(plan.chunk_len)
        .enumerate()
        .map(|(ci, chunk)| -> Result<Pass1> {
            let first_index = (ci * plan.chunk_len) as u16;
            let mut stats = FocusStats::new(geom);
            let mut clip = ClipCensus::new(geom);
            let mut scratch = Scratch::new_with_warp(geom, false, warps.is_some());
            let mut flat = None;
            let mut flat_frames: Vec<(u16, FrameFlat)> = Vec::with_capacity(chunk.len());
            let mut flux: Vec<(u16, Flux)> = Vec::new();
            let mut drift = photometric::LevelDrift::new();
            let mut t = Timings::default();

            for (offset, path) in chunk.iter().enumerate() {
                let index = first_index + offset as u16;
                if ctx.is_refused(index) {
                    continue;
                }
                let frame = ctx.field_for(path, index, &mut scratch, &mut t)?;
                // Read before `release`, and only ever `Some` under `auto`.
                // A frame whose level could not be read is simply not pushed:
                // `LevelDrift` then folds a smaller stack, and if that leaves
                // nothing the decision abstains rather than guessing.
                if let Some(level) = scratch.drift_level {
                    drift.push(level);
                }
                if let Some(r) = opts.flat_roi {
                    // Every frame, not only the middle one. The denominator of
                    // the noise invariant is the whole distribution (fact 441).
                    let g = roi_green(&frame, r, levels.black);
                    flat_frames.push((index, flat_ratio::frame_flat(&g, r.width, r.height)));
                    if index == middle {
                        flat = Some(g);
                    }
                }
                ctx.release(frame);
                if let Some(region) = photometric_region.as_deref() {
                    // Folded from the SAME luma the focus field was computed
                    // from, so the gain and the election describe one frame.
                    // No further intersection with warp coverage is needed:
                    // the merge fits the output grid so that every frame
                    // covers every pixel (the `fit_to_cover` enlargement), and
                    // an unregistered merge does not resample at all.
                    let mut f = Flux::new();
                    f.fold_covered(
                        &scratch.luma,
                        region,
                        f32::from(CONTAINER_MAX_DN) - levels.black,
                    );
                    flux.push((index, f));
                }
                stats
                    .fold(index, &scratch.reg)
                    .map_err(|e| map_dim_err(index, e))?;
                clip.fold(&scratch.clipped)
                    .map_err(|e| map_dim_err(index, e))?;
            }
            Ok(Pass1 {
                stats,
                clip,
                flat,
                flat_frames,
                flux,
                drift,
                t,
            })
        })
        .reduce_with(|a, b| match (a, b) {
            (Ok(mut a), Ok(b)) => {
                a.stats.absorb(&b.stats).map_err(|e| map_dim_err(0, e))?;
                a.clip.absorb(&b.clip).map_err(|e| map_dim_err(0, e))?;
                a.flat = a.flat.or(b.flat);
                a.flat_frames.extend(b.flat_frames);
                a.flux.extend(b.flux);
                a.drift.absorb(&b.drift);
                a.t.add(b.t);
                Ok(a)
            }
            (Err(e), _) | (Ok(_), Err(e)) => Err(e),
        })
        .expect("at least one chunk")?;
    let pass1_secs = t1.elapsed().as_secs_f64();

    ensure!(
        p1.stats.frames_folded() as usize == expected,
        "pass one folded {} frames, expected {}",
        p1.stats.frames_folded(),
        expected
    );

    if let Some(path) = election_map_path(opts) {
        write_election_map(&path, p1.stats.best_index(), geom)?;
    }
    if let Some(dir) = dump::dump_dir() {
        dump::write_u16(
            &dir.join("best_index.npy"),
            geom.width,
            geom.height,
            p1.stats.best_index(),
        )?;
        dump::write_f32(
            &dir.join("best_focus.npy"),
            geom.width,
            geom.height,
            p1.stats.best_focus(),
        )?;
        eprintln!(
            "merge state     : wrote best_index.npy + best_focus.npy to {} ({}x{} plane grid)",
            dir.display(),
            geom.width,
            geom.height
        );
        eprintln!();
    }

    let n = paths.len() as f64;
    eprintln!("--- pass one: regularised winner field (MEASURED) ---");
    eprintln!(
        "wall clock      : {pass1_secs:.3} s  ({:.1} ms/frame)",
        1000.0 * pass1_secs / n
    );
    eprintln!(
        "  decode        : {:.3} s summed across workers ({:.1} ms/frame)",
        p1.t.decode,
        1000.0 * p1.t.decode / n
    );
    eprintln!(
        "  focus + reg   : {:.3} s summed across workers ({:.1} ms/frame)",
        p1.t.work,
        1000.0 * p1.t.work / n
    );
    eprintln!();

    // ---- the auto decision ------------------------------------------------
    //
    // Made here, between the passes, because the drift cannot be known until
    // pass one has read every frame. `auto` therefore builds the region and
    // folds the flux as if the correction were on, and then either keeps the
    // map or drops it. Dropping it makes pass two byte-identical to `off`;
    // that is proved by SHA-256 in M125, not argued from this comment.
    //
    // Discipline 862: `unknown` must not collapse into `no`. Every path out of
    // here prints which of the three states it reached -- APPLIED, DECLINED, or
    // ABSTAINED with a numbered reason -- and an abstention falls back to the
    // default loudly. The precedent not to repeat is STREHL_FIX_CA, a
    // byte-identical no-op under STREHL_ALIGN=0 that says nothing at all.
    let auto_decision = if photometric_mode == PhotometricMode::Auto {
        let d = auto_abstention.map_or_else(
            || photometric::auto_decide(expected, p1.drift.dpp()),
            photometric::AutoDecision::Abstain,
        );
        eprintln!("--- photometric auto decision (M125) ---");
        eprintln!(
            "drift estimator : mean CFA G1 level over the active area, per frame, read before \
             registration and before any gain (M24's estimator, promoted)"
        );
        match p1.drift.dpp() {
            Some(dpp) => eprintln!(
                "measured drift  : {dpp:.4}% peak-to-peak over {} frame(s)",
                p1.drift.len()
            ),
            None => eprintln!(
                "measured drift  : UNAVAILABLE from {} folded frame(s)",
                p1.drift.len()
            ),
        }
        eprintln!(
            "threshold       : {:.2}% (leave-one-out over M122's 14-stack corpus; \
             pre-registered before scoring)",
            photometric::AUTO_DRIFT_THRESHOLD_PCT
        );
        match d {
            photometric::AutoDecision::Apply { drift_pct } => eprintln!(
                "AUTO: APPLIED    drift {drift_pct:.3}% is at or above the {:.2}% threshold",
                photometric::AUTO_DRIFT_THRESHOLD_PCT
            ),
            photometric::AutoDecision::Decline { drift_pct } => {
                eprintln!(
                    "AUTO: DECLINED   drift {drift_pct:.3}% is below the {:.2}% threshold",
                    photometric::AUTO_DRIFT_THRESHOLD_PCT
                );
                eprintln!(
                    "                  This is a DECISION on a measurement, not a failure to \
                     decide. The render is byte-identical to --photometric off."
                );
            }
            photometric::AutoDecision::Abstain(why) => {
                eprintln!("AUTO: ABSTAINED  {why}");
                eprintln!(
                    "                  falling back to the default (off) LOUDLY, not silently. \
                     The render is byte-identical to --photometric off."
                );
            }
        }
        eprintln!(
            "  CAVEAT        : the threshold's held-out margin over always-on is +0.0043 on \
             M122's B12n, and 104% of that margin is a single stack (bee-3-cpl). The rule \
             survives 12 of 14 single-subject deletions, and the training objective is flat \
             from 1.64% to 8.45%. This is enough to offer auto as opt-in and NOT enough to \
             move the default, which is why the default did not move."
        );
        eprintln!();
        Some(d)
    } else {
        None
    };

    // ---- the photometric fit ----------------------------------------------
    //
    // Fitted here, between the passes, because the gains cannot be known until
    // pass one has read every frame. Pass two then merges corrected data while
    // the gate compares against pass one's uncorrected winner field -- which is
    // legitimate precisely because the correction is election-neutral: the
    // corrected regularised response is the uncorrected one.
    let fit_region = match auto_decision {
        // `auto` declined or abstained: drop the region, and with it the map.
        Some(d) if !d.applies() => None,
        _ => photometric_region,
    };
    let photometric_map = match fit_region {
        None => None,
        Some(_) => {
            let mut per_frame: Vec<Flux> = (0..paths.len()).map(|_| Flux::new()).collect();
            let mut folded = 0usize;
            for (index, f) in &p1.flux {
                per_frame[*index as usize] = *f;
                folded += 1;
            }
            ensure!(
                folded == expected,
                "photometric flux was folded for {folded} frames but {expected} were merged"
            );
            let map = PhotometricMap::from_flux(&per_frame, middle as usize)
                .context("fitting the photometric gains")?;
            eprintln!("--- photometric fit (MEASURED) ---");
            eprintln!(
                "statistic       : MEAN over the region, never a median. M28 §6 and M99 both \
                 measured the statistic dominating the region -- 368x between them -- because a \
                 median over a subject-weighted area absorbs focus signal and calls it gain."
            );
            eprintln!(
                "reference       : frame {middle} (gain 1.0 by definition)\n\
                 gain span       : {:.4} (max/min across {} frames)",
                map.span(),
                map.len()
            );
            if map.refused_count() > 0 {
                eprintln!(
                    "  REFUSED       : {} frame(s) could not be fitted and are merged \
                     UNCORRECTED at gain 1.0, not dropped -- their geometry is still good. \
                     {}",
                    map.refused_count(),
                    (0..map.len())
                        .filter_map(|i| map.refusal(i).map(|why| format!("[{i}: {why}]")))
                        .take(4)
                        .collect::<Vec<_>>()
                        .join(" ")
                );
            }
            eprintln!(
                "  CAVEAT        : this corrects frame LEVEL. It is not a quality claim. M99's \
                 headline +6.88% early-decile figure was fitted over an UN-eroded region that \
                 leaks 3.63% of flux across its own perimeter, so that number is an inflated \
                 upper bound of unmeasured size and is not reproduced here."
            );
            // U4. The fit ran and produced nothing to apply. This is already a
            // byte-identical no-op -- every gain is exactly 1.0, and
            // `field_for` skips the scaling at gain 1.0 -- so nothing about the
            // render changes here. What changes is that it is now SAID. M122
            // measured this on `dry-erase-marker-head-cpl`, where all 100
            // frames were refused and the A0/A1 arms came out byte-identical,
            // and the previous code reported that as a successful correction.
            if photometric_mode == PhotometricMode::Auto
                && (map.span() == 1.0 || map.refused_count() == map.len())
            {
                let why = photometric::AutoAbstention::NoCorrectionAvailable {
                    refused: map.refused_count(),
                    frames: map.len(),
                };
                eprintln!("AUTO: ABSTAINED  {why}");
                eprintln!(
                    "                  the map is a no-op, so this render is byte-identical to \
                     --photometric off. Reported rather than passed off as a correction."
                );
            }
            eprintln!();
            Some(map)
        }
    };

    let ctx = Ctx {
        photometric: photometric_map.as_ref(),
        // Pass one has already read every level; re-reading them in pass two
        // would pay the fold twice for one answer that is already decided.
        measure_drift: false,
        ..ctx
    };

    // ---- pass two: gated average ------------------------------------------
    let t2 = Instant::now();
    let veil_on = veil_enabled();
    let veil_margin = veil_margin();
    let veil_floor = veil_luma_floor();
    // Diagnostic arm. See `Estimator::veil_dispersion`: debiasing by the
    // OBSERVED spread is the right diagnosis of the far-field lift and the
    // wrong operator at a veiled pixel, because the observed spread there is
    // mostly the veil signal itself. Off unless asked for.
    let veil_dispersion = std::env::var("STREHL_VEIL_DISPERSION")
        .map(|v| v != "0" && !v.is_empty())
        .unwrap_or(false);
    // The gate is built in two stages, and the split between them is the point.
    //
    // Stage one asks the per-pixel question -- *is this pixel's election
    // chasing noise* -- against a cut taken from QUANTILES OF THIS IMAGE'S OWN
    // incoherence distribution, never from a constant. A fixed number is a
    // different test on every subject depending on where that subject's
    // distribution falls relative to it, which is exactly how the previous gate
    // failed: it borrowed the merge's `--gate` significance cut, that cut landed
    // at `coffee-bean`'s median, and the gate kept the featureless far
    // background while excluding the rim. See `BUILD-HALO.md` section 32.
    //
    // 0.55 is the split the out-of-crate mask used to trace the silhouette on
    // `lavendar` and `flower-bud` (`experiments/BUILD-HALO/depth_profile.py`),
    // where two luminance-threshold silhouettes had failed.
    //
    // Stage two is what the veil actually ramps on: the FRACTION of each
    // neighbourhood that answered yes. Gating on stage one directly wrote a
    // lacework -- the correction toggling at the scale of paper fibres, because
    // whether one fibre was resolved somewhere in the bracket is a true but
    // invisible per-pixel fact. Section 33. A veil has the scale of the object
    // casting it, so the gate is given that scale too.
    //
    // The stage-two thresholds are constants and are allowed to be, because a
    // fraction carries no scene units: "a quarter of this neighbourhood" means
    // the same thing on every subject, which is precisely what the borrowed
    // absolute cut of section 32 did not.
    const VEIL_SUPPORT_LO: f32 = 0.25;
    const VEIL_SUPPORT_HI: f32 = 0.75;
    let veil_incoherence: Option<Vec<f32>> = veil_on.then(|| {
        let sd = strehl_core::election_coherence::incoherence(p1.stats.best_index(), geom);
        let cut = strehl_core::election_coherence::quantile(&sd, 0.55);
        let support = strehl_core::election_coherence::incoherent_fraction(&sd, geom, cut);
        // Stage three: how much of the correction this pixel is owed.
        //
        // Stages one and two say the envelope is SAFE here. They do not say it
        // is NEEDED here, and on `coffee-bean` those differ over most of the
        // frame: dead ground 900 px from the bean is maximally safe and carries
        // no veil, because a veil is cast by an occluder and there is no
        // occluder within reach of it. Treating it anyway lifted the clean far
        // field 6.04% and turned a shape correction into a gain change.
        //
        // Scaling by proximity to resolved content restores the fall-off the
        // physical term actually has. The normaliser is this image's own p99
        // rather than a constant, for the same reason the stage-one cut is:
        // proximity is measured in "fraction of a window that is occluder", and
        // how much of a window a subject fills is a property of the subject.
        let prox = strehl_core::election_coherence::occluder_proximity(&sd, geom, cut);
        let full = strehl_core::election_coherence::quantile(&prox, 0.99).max(1e-6);
        // Referring this product to its own p99 as well was built and measured
        // and is REFUTED, on the criterion that was specified. It flattens the
        // middle of the profile harder (band 16-30 px reaches 0.7676 of the far
        // field against 0.7111) but it does so by opening the gate from 16.56%
        // to 50.74% of the plane, and it pays for the middle with the two things
        // that were actually asked for: the silhouette band 1-4 px goes back to
        // worsening, 0.3220 -> 0.3158, and the clean far field lifts +2.82%
        // instead of +0.30%. See BUILD-HALO.md section 33.6.
        support
            .iter()
            .zip(prox.iter())
            .map(|(&s, &p)| s * (p / full).clamp(0.0, 1.0))
            .collect()
    });
    let (veil_lo, veil_hi) = (VEIL_SUPPORT_LO, VEIL_SUPPORT_HI);
    // Refused, not silently disabled. Where no neighbourhood anywhere in the
    // frame reads as dead ground there is nothing for the envelope to claim,
    // and applying it anyway would put it on resolved depth -- the one place
    // the specification forbids. Read at p99.9 rather than the max so a handful
    // of hot pixels cannot answer for the frame.
    let veil_reach = veil_incoherence
        .as_deref()
        .map(|s| strehl_core::election_coherence::quantile(s, 0.999))
        .unwrap_or(0.0);
    ensure!(
        !veil_on || veil_reach > VEIL_SUPPORT_LO,
        "STREHL_VEIL cannot separate dead ground from resolved depth on this \
         stack: the most incoherent neighbourhood in the frame is only \
         {veil_reach:.3} incoherent against a {VEIL_SUPPORT_LO:.2} floor, so \
         there is no silhouette to gate on"
    );
    // Refused, not silently accepted. The envelope is a per-pixel maximum over
    // the bracket, so on a bracket whose level drifts it returns the
    // highest-EXPOSURE frame rather than the least-VEILED one, and reports a
    // confident correction that is really a measurement of the drift. This was
    // observed directly: flower-bud drifts 18.3% and the uncorrected envelope
    // raised the far field by 1520 DN, which is the drift, not the veil.
    ensure!(
        !veil_on || photometric_map.is_some(),
        "STREHL_VEIL needs --photometric on (or auto): the veil envelope is a \
         maximum across frames, and without level normalisation it selects the \
         brightest exposure rather than the least veiled sample"
    );
    let mut p2 = paths
        .par_chunks(plan.chunk_len)
        .enumerate()
        .map(|(ci, chunk)| -> Result<Pass2> {
            let first_index = (ci * plan.chunk_len) as u16;
            let mut est: Vec<Estimator> = opts
                .gates
                .iter()
                .map(|g| {
                    // THE CRUX. `Gate::new` denominates the threshold in the
                    // compiled-in FOCUS_NOISE_SD; under --focus it must be
                    // denominated in the scale the host MEASURED for the
                    // operator that actually produced this field. The default
                    // arm is `Gate::new` verbatim, so the byte-freezes see the
                    // same constant they were baselined against.
                    //
                    // Fact 631 is why this is a substitution and not a
                    // correction: t/k prices a miscalibration, it does not undo
                    // one. The number below comes from calibrating the real
                    // operator, never from scaling the shipped constant.
                    let gate = match ctx.focus_op {
                        Some(op) => Gate::with_noise_sd(*g, op.calibration().response_sd()),
                        None => Gate::new(*g),
                    };
                    let mut e = Estimator::new(&p1.stats, gate);
                    if veil_on {
                        e.enable_veil_from_incoherence(
                            veil_incoherence
                                .as_deref()
                                .expect("refused above if absent"),
                            veil_lo,
                            veil_hi,
                            veil_margin,
                            veil_floor,
                        );
                        e.set_veil_dispersion(veil_dispersion);
                    }
                    e
                })
                .collect();
            let mut selector = match (opts.flat_roi, opts.detail_roi) {
                (Some(flat), Some(detail)) => Some(SelectorRois::new(flat, detail)),
                _ => None,
            };
            let mut tf = opts.stats.then(|| ThroughFocus::new(&p1.stats));
            let mut placebo = (opts.stats && opts.stats_placebo)
                .then(|| ThroughFocus::new_permuted(&p1.stats, &perm));
            let mut scratch = Scratch::new_with_warp(geom, opts.stats, warps.is_some());
            let mut t = Timings::default();

            for (offset, path) in chunk.iter().enumerate() {
                let index = first_index + offset as u16;
                if ctx.is_refused(index) {
                    continue;
                }
                let frame = ctx.field_for(path, index, &mut scratch, &mut t)?;
                let t0 = Instant::now();
                let mut err = None;
                for e in est.iter_mut() {
                    if let Err(e) = e.fold_censored(index, &frame, &scratch.reg, CONTAINER_MAX_DN) {
                        err = Some(map_dim_err(index, e));
                        break;
                    }
                }
                if err.is_none()
                    && let Some(selector) = selector.as_mut()
                {
                    selector.fold(&frame, index, p1.stats.best_index(), geom, levels.black);
                }
                ctx.release(frame);
                if let Some(e) = err {
                    return Err(e);
                }
                if let Some(tf) = tf.as_mut() {
                    tf.fold(index, &scratch.fine, &scratch.reg)
                        .map_err(|e| map_dim_err(index, e))?;
                }
                if let Some(p) = placebo.as_mut() {
                    p.fold(perm[index as usize], &scratch.fine, &scratch.reg)
                        .map_err(|e| map_dim_err(index, e))?;
                }
                t.work += t0.elapsed().as_secs_f64();
            }
            Ok(Pass2 {
                est,
                selector,
                tf,
                placebo,
                t,
            })
        })
        .reduce_with(|a, b| match (a, b) {
            (Ok(mut a), Ok(b)) => {
                for (x, y) in a.est.iter_mut().zip(b.est.iter()) {
                    x.absorb(y).map_err(|e| map_dim_err(0, e))?;
                }
                if let (Some(x), Some(y)) = (a.selector.as_mut(), b.selector.as_ref()) {
                    x.absorb(y);
                }
                if let (Some(x), Some(y)) = (a.tf.as_mut(), b.tf.as_ref()) {
                    x.absorb(y).map_err(|e| map_dim_err(0, e))?;
                }
                if let (Some(x), Some(y)) = (a.placebo.as_mut(), b.placebo.as_ref()) {
                    x.absorb(y).map_err(|e| map_dim_err(0, e))?;
                }
                a.t.add(b.t);
                Ok(a)
            }
            (Err(e), _) | (Ok(_), Err(e)) => Err(e),
        })
        .expect("at least one chunk")?;
    let pass2_secs = t2.elapsed().as_secs_f64();

    // The veil envelope is applied once, after every chunk has been reduced in,
    // because a maximum over a subset is not a maximum over the bracket.
    if veil_on {
        for (g, e) in opts.gates.iter().zip(p2.est.iter_mut()) {
            let d = e.focus_deciles();
            eprintln!(
                "veil: best_focus deciles p10..p90 = [{}]",
                d.iter()
                    .map(|x| format!("{x:.4}"))
                    .collect::<Vec<_>>()
                    .join(", ")
            );
            let r = e.apply_veil(&noise, levels.black);
            if r.declined {
                // A decline and a no-op produce the same picture, and only this
                // line tells them apart.
                eprintln!(
                    "veil: gate {g} DECLINED -- backdrop {:.0} DN is not brighter than \
                     foreground {:.0} DN (polarity {:+.0} DN). Veiling runs toward the \
                     occluder's own level, so an upper envelope here would select the \
                     most-veiled sample at every background pixel. Nothing was touched.",
                    r.backdrop_dn, r.foreground_dn, r.polarity_dn
                );
                continue;
            }
            eprintln!(
                "veil: gate {g} dead-ground support {veil_lo:.2}..{veil_hi:.2} \
                 (reach {veil_reach:.3}) \
                 margin {veil_margin} sigma \
                 floor {veil_floor} x backdrop {:.0} DN = {:.0} DN \
                 (foreground {:.0} DN, polarity {:+.0} DN) \
                 -> eligible {:.2}% applied {:.2}% mean lift {:+.1} DN debias {:.2} sigma \
                 (dispersion {:.2}x modelled)",
                r.backdrop_dn,
                r.luma_floor_dn,
                r.foreground_dn,
                r.polarity_dn,
                100.0 * r.eligible as f64 / r.pixels as f64,
                100.0 * r.applied as f64 / r.pixels as f64,
                r.mean_lift_dn,
                r.debias_sigmas,
                r.dispersion_ratio
            );
        }
    }

    for e in &p2.est {
        ensure!(
            e.frames_folded() as usize == expected,
            "pass two folded {} frames, expected {}",
            e.frames_folded(),
            expected
        );
        ensure!(
            e.every_pixel_is_decided(),
            "some pixel admitted no frame at all; the winner is supposed to be unconditional"
        );
    }
    if let Some(path) = n_eff_map_path(opts) {
        // gates.len() == 1 was enforced before any frame was read, so est[0]
        // is unambiguously the gate this map belongs to.
        let est = &p2.est[0];
        write_n_eff_map(&path, est.n_eff(), est.frames_folded(), geom)?;
    }
    if let Some(selector) = &p2.selector {
        ensure!(
            selector.is_complete(),
            "the gate-zero selector reference did not capture every requested ROI pixel"
        );
    }

    if let Some(dir) = dump::dump_dir() {
        for e in &p2.est {
            let name = format!("n_eff_gate{:.2}.npy", e.gate().threshold);
            dump::write_u16(&dir.join(&name), geom.width, geom.height, e.n_eff())?;
            eprintln!("merge state     : wrote {} to {}", name, dir.display());
        }
        eprintln!();
    }

    eprintln!("--- pass two: gated average (MEASURED) ---");
    eprintln!(
        "wall clock      : {pass2_secs:.3} s  ({:.1} ms/frame, {} accumulators)",
        1000.0 * pass2_secs / n,
        opts.gates.len()
    );
    eprintln!(
        "  decode        : {:.3} s summed across workers ({:.1} ms/frame)",
        p2.t.decode,
        1000.0 * p2.t.decode / n
    );
    eprintln!(
        "  field + gate  : {:.3} s summed across workers ({:.1} ms/frame)",
        p2.t.work,
        1000.0 * p2.t.work / n
    );
    eprintln!(
        "total           : {:.3} s  (+{prologue_secs:.3} s prologue), {:.1} MB/s over {:.1} MB",
        pass1_secs + pass2_secs,
        input_bytes as f64 / 1e6 / (pass1_secs + pass2_secs),
        input_bytes as f64 / 1e6
    );
    eprintln!(
        "in-flight frames: {} peak, bound {} (never O(N))",
        peak_live.load(Ordering::Relaxed),
        plan.chunks
    );
    eprintln!();

    report(
        opts,
        &p2,
        &p1,
        geom,
        levels,
        &noise,
        middle,
        ctx.focus_op
            .map_or(FOCUS_NOISE_SD, |op| op.calibration().response_sd()),
    )?;
    if opts.stats {
        report_statistics(opts, &p2, &p1.clip, geom, levels, &noise, &perm)?;
    }

    // ---- pass three: the M87 occlusion-halo correction --------------------
    //
    // A THIRD pass, and only when asked for. Passes one and two are untouched,
    // so with the correction off the merge is byte-for-byte what it was and the
    // corpus's frozen numbers cannot move. See `halo` for why it is off by
    // default: it is cosmetic, and against ground truth it makes the image
    // measurably more wrong.
    //
    // EVERY STATISTIC THIS COMMAND PRINTS HAS ALREADY BEEN PRINTED BY HERE.
    // `report` and `report_statistics` ran above, so no number in the output
    // above reflects this correction. That is not merely an ordering accident
    // that could be repaired by moving this block earlier -- MOVING IT WOULD
    // CHANGE NOTHING. The correction never touches `p2.est`; it is carried to
    // `write_merged` in the `halo` side-channel and applied as the pixels are
    // written. The reported statistics describe the accumulators, the gate and
    // the election, not the pixels on disk.
    //
    // The same is true of the veil, which *does* mutate the estimator: it moved
    // 18.57% of flower-bud's pixels and changed zero reported statistics
    // (measured, section 31). So the rule generalises to every post-merge
    // correction, present and future:
    //
    //     A/B-ING A POST-MERGE CORRECTION ON STREHL'S PRINTED NUMBERS RETURNS A
    //     NULL WHETHER OR NOT IT WORKS. RE-READ THE OUTPUT TIFF INSTEAD.
    if halo::enabled() && opts.out.is_none() {
        eprintln!(
            "halo fix        : REQUESTED ({}=1) BUT SKIPPED -- there is no --out, so there is no \
             image to correct and nothing above or below reflects it.",
            halo::FIX_ENV
        );
        eprintln!();
    }
    let halo_fix = if halo::enabled() && opts.out.is_some() {
        let est = &p2.est[0];
        let t3 = Instant::now();
        let luma: Vec<f32> = (0..geom.pixels())
            .map(|i| (est.green_mean(i) - levels.black).max(0.0))
            .collect();
        let hplan = halo::Plan::build(&luma, p1.stats.best_index(), geom, halo::delta_in_use());
        drop(luma);
        eprintln!("--- pass three: occlusion-halo correction (M87, COSMETIC) ---");
        eprintln!(
            "halo fix        : ON ({}=1). delta {} frames, yoke {:.0} px.",
            halo::FIX_ENV,
            hplan.delta,
            halo::YOKE
        );
        eprintln!(
            "                  subject {:.2}% of pixels at Otsu tau {:.0} DN; {} treated ({:.3}%).",
            100.0 * hplan.foreground_px as f64 / geom.pixels() as f64,
            hplan.tau,
            hplan.treated_len(),
            100.0 * hplan.treated_len() as f64 / geom.pixels() as f64
        );
        let pass = paths
            .par_chunks(plan.chunk_len)
            .enumerate()
            .map(|(ci, chunk)| -> Result<halo::Pass> {
                let first_index = (ci * plan.chunk_len) as u16;
                let mut acc = halo::Pass::new(&hplan);
                let mut scratch = Scratch::new_with_warp(geom, false, warps.is_some());
                let mut t = Timings::default();
                for (offset, path) in chunk.iter().enumerate() {
                    let index = first_index + offset as u16;
                    if ctx.is_refused(index) {
                        continue;
                    }
                    let frame = ctx.field_for(path, index, &mut scratch, &mut t)?;
                    acc.fold(&hplan, index, &frame, &scratch.reg);
                    ctx.release(frame);
                }
                Ok(acc)
            })
            .reduce_with(|a, b| match (a, b) {
                (Ok(mut a), Ok(b)) => {
                    a.absorb(&b);
                    Ok(a)
                }
                (Err(e), _) | (Ok(_), Err(e)) => Err(e),
            })
            .expect("at least one chunk")?;
        let fix = pass.finish(&hplan);
        eprintln!(
            "                  {} of {} treated pixels re-elected; {} kept their original value \
             because every frame was inside the forbidden band.",
            fix.treated - fix.undecided,
            fix.treated,
            fix.undecided
        );
        if fix.treated > 0 && fix.undecided == fix.treated {
            // Measured on a 22-frame stack: 793,776 pixels treated, 0 re-elected.
            // `|k - k_F| >= delta` is unsatisfiable when the stack is no deeper
            // than `delta`, so the pass is a guaranteed no-op and the banner
            // above would otherwise be the only thing the user reads.
            eprintln!(
                "halo fix        : WARNING -- ON but a COMPLETE NO-OP. No treated pixel had any \
                 frame at least {} from k_F. A stack of {} frames cannot satisfy that; the output \
                 is identical to the uncorrected merge.",
                hplan.delta,
                paths.len()
            );
        }
        eprintln!(
            "                  This is NOT a fidelity improvement. On a synthetic scene with known \
             truth it cuts the halo metric 79.8% and raises RMSE against truth 254.6%."
        );
        eprintln!("wall clock      : {:.3} s", t3.elapsed().as_secs_f64());
        eprintln!();
        Some(fix)
    } else {
        None
    };

    if let Some(path) = &opts.out {
        let restore = match (
            strehl_core::restore::gain_cap_from_env(),
            alignment.as_ref(),
        ) {
            (Some(cap), Some((m, _, _))) => {
                ensure_restoration_supported(m.resampler())?;
                Some(strehl_core::restore::RestorePlan {
                    resampler: m.resampler(),
                    gain_cap: cap,
                    noise: &noise,
                })
            }
            _ => None,
        };
        write_merged_observed(
            Merged::Estimated {
                est: &p2.est[0],
                halo: halo_fix.as_ref(),
            },
            levels,
            wb,
            xyz_to_cam.as_ref(),
            opts.space,
            opts.demosaic,
            exposure,
            restore,
            path,
            None,
            opts.linear_master.as_deref(),
            None,
        )?;
    }
    Ok(())
}

/// The number of CFA planes the band merge carries, and the order it carries
/// them in: `R`, `G1`, `G2`, `B` -- RGGB, matching `CfaPlane::rggb_at`.
///
/// Deliberately NOT `CfaPlane::ALL`, which is `[R, G1, B, G2]`. Both orders are
/// self-consistent; what matters is that the order the planes are folded in is
/// the order [`band_slot`] reads them back out in, and stating it once here is
/// what makes that checkable.
const BAND_PLANES: usize = 4;

/// `(dx, dy)` of each plane inside the 2x2 quad, in [`BAND_PLANES`] order.
const BAND_PLANE_OFFSETS: [(usize, usize); BAND_PLANES] = [(0, 0), (1, 0), (0, 1), (1, 1)];

/// Which slot of a [`BandMerge`] output holds a given CFA site.
const fn band_slot(p: CfaPlane) -> usize {
    match p {
        CfaPlane::R => 0,
        CfaPlane::G1 => 1,
        CfaPlane::G2 => 2,
        CfaPlane::B => 3,
    }
}

/// The two coordinate systems an early-Crop pyramid must keep distinct.
///
/// `full` is the reference plane on which every similarity, optical profile
/// and CFA gather is evaluated. `rect` is the compact destination domain that
/// is allowed to enter a pyramid. Keeping both in one value prevents a local
/// Crop coordinate from being mistaken for a full-plane warp coordinate.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct PyramidDomain {
    full: PlaneGeometry,
    rect: align_cmd::CropRect,
}

impl PyramidDomain {
    fn whole(full: PlaneGeometry) -> Self {
        Self {
            full,
            rect: align_cmd::CropRect::whole(full),
        }
    }

    fn cropped(full: PlaneGeometry, rect: align_cmd::CropRect) -> Result<Self> {
        ensure!(
            rect.width > 0 && rect.height > 0,
            "Crop rectangle at {},{} is empty ({}x{})",
            rect.x,
            rect.y,
            rect.width,
            rect.height
        );
        let right = rect
            .x
            .checked_add(rect.width)
            .context("Crop rectangle x extent overflowed")?;
        let bottom = rect
            .y
            .checked_add(rect.height)
            .context("Crop rectangle y extent overflowed")?;
        ensure!(
            right <= full.width && bottom <= full.height,
            "Crop rectangle {},{} {}x{} does not fit the full {}x{} plane",
            rect.x,
            rect.y,
            rect.width,
            rect.height,
            full.width,
            full.height
        );
        Ok(Self { full, rect })
    }

    fn analysis(self) -> PlaneGeometry {
        self.rect.geometry()
    }

    fn is_cropped(self) -> bool {
        !self.rect.is_whole(self.full)
    }
}

/// Resolve the Pyramid domain only after coverage geometry is known.
///
/// Crop without a `Cropped` fit is an error, not permission to fall back to
/// the old full-plane merge. Scale and the explicit uncovered control retain
/// the historical full-plane domain exactly.
fn pyramid_domain(
    full: PlaneGeometry,
    mode: align_cmd::CoverMode,
    fit: Option<&align_cmd::CoverFit>,
) -> Result<PyramidDomain> {
    if mode != align_cmd::CoverMode::Crop {
        return Ok(PyramidDomain::whole(full));
    }
    if let Some(rect) = fit.copied().and_then(align_cmd::CoverFit::rect) {
        return PyramidDomain::cropped(full, rect);
    }
    match fit {
        Some(align_cmd::CoverFit::Cropped { .. }) => {
            unreachable!("Cropped fits carry a rectangle")
        }
        Some(align_cmd::CoverFit::Uncovered) => bail!(
            "--cover crop could not find a rectangle covered by every placed frame; \
             refusing to merge the uncovered full plane"
        ),
        Some(align_cmd::CoverFit::Scaled(_)) => bail!(
            "internal error: --cover crop resolved to a scaled fit instead of a Crop rectangle"
        ),
        None => bail!(
            "--cover crop requires alignment geometry, but alignment is off; \
             refusing to merge the uncovered full plane"
        ),
    }
}

/// Copy CFA sites from a full warped destination into a compact analysis grid.
///
/// The origin is applied only while addressing the already-warped full plane.
/// Transform centres, CA and interpolation therefore stay in the original
/// coordinate system, while no destination sample outside `domain.rect` can
/// enter luma, variance or any pyramid.
#[allow(clippy::too_many_arguments)]
fn extract_planes(
    data: &[u16],
    stride: usize,
    active_x: usize,
    active_y: usize,
    black: f32,
    domain: PyramidDomain,
    offsets: &[(usize, usize)],
    planes: &mut [Vec<f32>],
) -> Result<()> {
    extract_planes_bands(
        data, stride, active_x, active_y, black, domain, offsets, planes, None, None,
    )
}

/// [`extract_planes`] of only the rows in the gather bands `only` marks
/// (`WarpScratch::bands`, full-plane rows), and in a band with `columns`
/// (`WarpScratch::columns`, full-plane columns) only those; other samples
/// are left as they are.
#[allow(clippy::too_many_arguments)]
fn extract_planes_bands(
    data: &[u16],
    stride: usize,
    active_x: usize,
    active_y: usize,
    black: f32,
    domain: PyramidDomain,
    offsets: &[(usize, usize)],
    planes: &mut [Vec<f32>],
    only: Option<&[bool]>,
    columns: Option<&[Vec<(usize, usize)>]>,
) -> Result<()> {
    ensure!(
        offsets.len() == planes.len(),
        "{} CFA offsets were supplied for {} destination planes",
        offsets.len(),
        planes.len()
    );
    let local = domain.analysis();
    ensure!(
        planes.iter().all(|plane| plane.len() == local.pixels()),
        "compact CFA destinations must each contain {} samples",
        local.pixels()
    );
    let last_sensor_x = active_x
        .checked_add(2 * (domain.rect.x + local.width))
        .context("Crop sensor x extent overflowed")?;
    let last_sensor_y = active_y
        .checked_add(2 * (domain.rect.y + local.height))
        .context("Crop sensor y extent overflowed")?;
    ensure!(
        last_sensor_x <= stride && last_sensor_y * stride <= data.len(),
        "Crop rectangle exceeds the decoded active area"
    );

    #[cfg(feature = "native-signed-black")]
    let signed_black = native_signed_black::enabled()?;

    planes
        .par_iter_mut()
        .zip(offsets.par_iter().copied())
        .for_each(|(out, (dx, dy))| {
            out.par_chunks_mut(local.width)
                .enumerate()
                .filter(|(local_y, _)| {
                    only.is_none_or(|m| {
                        m.get((domain.rect.y + local_y) / align_cmd::BAND_ROWS)
                            .copied()
                            .unwrap_or(false)
                    })
                })
                .for_each(|(local_y, dst)| {
                    let full_y = domain.rect.y + local_y;
                    let row =
                        (active_y + 2 * full_y + dy) * stride + active_x + 2 * domain.rect.x + dx;
                    let whole = [(0, local.width)];
                    let spans = local_columns(
                        columns,
                        full_y / align_cmd::BAND_ROWS,
                        domain.rect.x,
                        local.width,
                    );
                    for &(a, b) in spans.as_deref().unwrap_or(&whole) {
                        for (local_x, value) in
                            dst[a..b].iter_mut().enumerate().map(|(i, v)| (a + i, v))
                        {
                            #[cfg(not(feature = "native-signed-black"))]
                            {
                                *value = (f32::from(data[row + 2 * local_x]) - black).max(0.0);
                            }
                            #[cfg(feature = "native-signed-black")]
                            {
                                let sample = f32::from(data[row + 2 * local_x]) - black;
                                *value = if signed_black {
                                    sample
                                } else {
                                    sample.max(0.0)
                                };
                            }
                        }
                    }
                });
        });
    Ok(())
}

/// A band's [`align_cmd::WarpScratch::columns`] (full-plane columns) as
/// columns of the analysis rectangle starting at `rect_x`, `width` wide;
/// `None` when the band has none (every column).
fn local_columns(
    columns: Option<&[Vec<(usize, usize)>]>,
    band: usize,
    rect_x: usize,
    width: usize,
) -> Option<Vec<(usize, usize)>> {
    let spans = columns?.get(band)?;
    Some(
        spans
            .iter()
            .map(|&(c0, c1)| {
                (
                    c0.saturating_sub(rect_x).min(width),
                    c1.saturating_sub(rect_x).min(width),
                )
            })
            .filter(|(a, b)| a < b)
            .collect(),
    )
}

/// A merged image ready to be developed, whichever backend produced it.
///
/// **Both variants answer in black-subtracted, non-negative DN.** That is the
/// one convention the write path needs and the one place the two backends
/// disagreed: the estimator accumulates raw sensor DN and the black level comes
/// off at the write, while the band merge folds planes that were
/// black-subtracted at decode and has nothing left to subtract. Pushing the
/// subtraction behind this enum is what lets **one** develop path -- one
/// exposure rule, one colour matrix, one set of caveats -- serve both, instead
/// of a second copy of the arithmetic that can drift from the first. The
/// example this merge came from carries exactly such a copy, with a comment
/// saying it "must stay that way".
///
/// The estimator's arithmetic is unchanged: `(raw - black).max(0.0)` happens
/// here rather than three lines later, in the same order, so the byte-frozen
/// measurement branch below still emits the bytes M85 proved.
enum Merged<'a> {
    /// [`MergeBackend::Estimator`] output, with its optional halo correction.
    Estimated {
        est: &'a Estimator,
        halo: Option<&'a halo::Fix>,
    },
    /// [`MergeBackend::Pyramid`] output: four collapsed planes in
    /// [`BAND_PLANES`] order on the quad grid.
    Bands {
        domain: PyramidDomain,
        planes: &'a [Vec<f32>],
    },
}

impl Merged<'_> {
    fn geometry(&self) -> PlaneGeometry {
        match self {
            Self::Estimated { est, .. } => est.geometry(),
            Self::Bands { domain, .. } => domain.analysis(),
        }
    }

    /// Black-subtracted, non-negative value at CFA site `p` of quad `i`.
    fn value(&self, p: CfaPlane, i: usize, black: f32) -> f32 {
        match self {
            Self::Estimated { est, halo } => {
                let raw = match halo {
                    Some(h) => h.value(est, p, i),
                    None => est.value(p, i),
                };
                (raw - black).max(0.0)
            }
            Self::Bands { planes, .. } => planes[band_slot(p)][i].max(0.0),
        }
    }

    /// Black-subtracted, non-negative mean of the quad's two green sites.
    ///
    /// The clamp is applied to the *mean*, not to each site, on both arms: that
    /// is what the estimator has always done and the two must agree, or the
    /// binned render and the demosaiced render of one image would disagree
    /// about green in the shadows.
    fn green_mean(&self, i: usize, black: f32) -> f32 {
        match self {
            Self::Estimated { est, halo } => {
                let raw = match halo {
                    Some(h) => h.green_mean(est, i),
                    None => est.green_mean(i),
                };
                (raw - black).max(0.0)
            }
            Self::Bands { planes, .. } => (0.5
                * (planes[band_slot(CfaPlane::G1)][i] + planes[band_slot(CfaPlane::G2)][i]))
                .max(0.0),
        }
    }
}

/// A frame started on the GPU (`BandWorker::gpu_start`), awaiting its finish.
#[cfg(feature = "gpu")]
enum GpuStarted {
    /// Not folded: a parity or preview skip, or a refused warp.
    Skipped(usize),
    Ready {
        index: usize,
        staged: strehl_gpu::Staged,
        /// The submitted probe and its interiors.
        probe: Option<(strehl_gpu::PendingProbe, Vec<[usize; 5]>)>,
        /// Its gather assembled a four-shot group (`STREHL_DEMOTED_NOISE`).
        assembled: bool,
        /// That group's colours' noise (P4's exact assembly).
        noise_scales: Option<[f32; 3]>,
    },
}

#[cfg(feature = "gpu")]
impl GpuStarted {
    fn index(&self) -> usize {
        match self {
            Self::Skipped(index) | Self::Ready { index, .. } => *index,
        }
    }
}
/// Per-frame buffers for the band merge, allocated once and reused across
/// canonical chunks.
struct BandWorker {
    #[cfg(feature = "temporal-energy")]
    config: MergeConfig,
    domain: PyramidDomain,
    /// This chunk's accumulator. Under a GPU fold the device holds the totals
    /// and this only counts frames: its totals are released.
    merge: BandMerge,
    /// `STREHL_OPTICAL_RESTORE`: the accumulator of every second folded
    /// frame; `merge` then holds the others. Each is a half-stack and their
    /// sum the full one. Alternating over the frames actually folded (not the
    /// index parity) keeps the halves balanced under `STREHL_FRAME_PARITY`.
    alt: Option<BandMerge>,
    /// Whether the next folded frame belongs to `alt`.
    half: bool,
    /// The CPU fold's workspace; `None` once a GPU fold is attached. Under
    /// GPU preparation `warp`, `planes`, `luma` and `var` are emptied too.
    fws: Option<FrameWorkspace>,
    warp: WarpScratch,
    planes: Vec<Vec<f32>>,
    luma: Vec<f32>,
    var: Vec<f32>,
    /// `None` when the measured floor is switched off, restoring the shipping
    /// white-noise gate exactly.
    floor: Option<gatefloor::Probe>,
    /// This frame's measured floor, filtered to the bands that are usable.
    beta: Vec<f32>,
    /// Running sum of the per-frame measured floors, so the banner can report
    /// the floor the merge ACTUALLY used rather than the compile-time constant
    /// it used to print. A banner that reports a number the code did not use is
    /// the failure mode this project exists to catch.
    beta_sum: Vec<f64>,
    beta_n: usize,
    #[cfg(feature = "native-green-cue")]
    green_cue: Option<strehl_core::pyramid::native_green_cue::Cue>,
    /// The GPU fold, when attached (`STREHL_GPU_FOLD=on`). It holds this
    /// chunk's accumulators on the device until [`BandWorker::finish_chunk`].
    #[cfg(feature = "gpu")]
    gpu: Option<strehl_gpu::GpuFold>,
    /// The GPU also prepares each frame (gather, probe, extraction).
    gpu_prep: bool,
    /// Round-3 plan R2: the chunk is read back only partly and finished on
    /// the device ([`device_finish_wanted`]); `Some(green view)` when set.
    device_finish: Option<bool>,
    /// The device accumulator a chunk folds into when there are no
    /// half-stacks: the first chunk's, then the second for every later chunk
    /// of a pass finished on the device (it is absorbed into the first after
    /// each chunk, as the host absorbs chunks).
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    chunk_acc: usize,
    /// `STREHL_FINISH_CHECK` on a pass finished on the device without
    /// half-stacks: every chunk also read back whole and absorbed on the host,
    /// as before round-3 plan R2, for the CPU's finish to compare with.
    check_merged: Option<BandMerge>,
    /// `STREHL_FINISH_CHECK=1`, read once per pass ([`finish_check`]).
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    finish_check: bool,
    /// Frames' luma read back from the device for the depth measurement
    /// taken during the fold.
    #[cfg(feature = "gpu")]
    luma_tap: LumaTap,
    /// What was folded, for a render that reads its shots a second time.
    seen: Option<pits::Seen>,
    /// The second read of such a render is under way on the card.
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    again: bool,
}

/// Under GPU preparation with the depth measured during the fold: each
/// frame's level-0 luma, copied on the device before the fold decomposes it,
/// is read back a frame or two later (never stalling the device) and handed
/// to `depth_guide::record` on the execution pool, a few frames at a time.
/// Wait until `done` holds for the count of records running (`busy`).
///
/// X1 review, the one-plane hang: the records are queued with `rayon::spawn`
/// from the fold's own thread, which puts them on the fold's pool. A pool of
/// one thread (a stack of one focal plane: the execution threads are bounded
/// by the frames) has no other thread to run them, and a plain wait on the
/// signal never ended. On a pool thread the wait runs this thread's own
/// queued work first (`rayon::yield_local`), so a record queued here is run
/// here; only with nothing of its own left does it sleep on the signal, and
/// then the records it waits for are running on other threads, which
/// signal. Off a pool it is the plain wait. The records are the same either
/// way (each reads its own frame and records by index).
#[cfg(any(feature = "gpu", test))]
fn wait_for_records(
    busy: &(std::sync::Mutex<usize>, std::sync::Condvar),
    done: impl Fn(usize) -> bool,
) {
    let (count, signal) = busy;
    loop {
        let n = count.lock().unwrap_or_else(|e| e.into_inner());
        if done(*n) {
            return;
        }
        if rayon::current_thread_index().is_none() {
            drop(signal.wait(n).unwrap_or_else(|e| e.into_inner()));
            continue;
        }
        drop(n);
        if matches!(rayon::yield_local(), Some(rayon::Yield::Executed)) {
            continue;
        }
        let n = count.lock().unwrap_or_else(|e| e.into_inner());
        if !done(*n) {
            // Bounded: a record queued here after the check runs at the
            // next turn of the loop.
            drop(
                signal
                    .wait_timeout(n, std::time::Duration::from_millis(20))
                    .unwrap_or_else(|e| e.into_inner()),
            );
        }
    }
}

#[cfg(test)]
mod record_wait_tests {
    /// X1 review, the one-plane hang: a fold pool of one thread (a stack of
    /// one focal plane) queues a record on its own pool (`rayon::spawn` from
    /// a pool thread) and then waits for it. The wait must let the record
    /// run.
    #[test]
    fn a_one_thread_pool_waiting_for_its_own_record_finishes() {
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            let pool = rayon::ThreadPoolBuilder::new()
                .num_threads(1)
                .build()
                .expect("a pool");
            pool.install(|| {
                let busy =
                    std::sync::Arc::new((std::sync::Mutex::new(1usize), std::sync::Condvar::new()));
                let record = std::sync::Arc::clone(&busy);
                rayon::spawn(move || {
                    *record.0.lock().unwrap_or_else(|e| e.into_inner()) -= 1;
                    record.1.notify_all();
                });
                super::wait_for_records(&busy, |n| n == 0);
            });
            let _ = tx.send(());
        });
        assert!(
            rx.recv_timeout(std::time::Duration::from_secs(10)).is_ok(),
            "the record never ran: the pool's only thread waits for it"
        );
    }

    /// X1 second review: the wait as `LumaTap` uses it (a bound on records
    /// in flight while queuing, then a wait for none) at pool widths one,
    /// two and many. Every record runs exactly once and the bound holds,
    /// also when the records use the pool themselves (`par_iter`, as
    /// `LumaReadback::read` does).
    #[test]
    fn records_run_once_within_the_bound_at_every_pool_width() {
        use rayon::prelude::*;
        use std::sync::atomic::{AtomicUsize, Ordering};
        use std::sync::{Arc, Condvar, Mutex};
        const RECORDS: usize = 40;
        const BOUND: usize = 6;
        for width in [1usize, 2, 8] {
            let (tx, rx) = std::sync::mpsc::channel();
            std::thread::spawn(move || {
                let pool = rayon::ThreadPoolBuilder::new()
                    .num_threads(width)
                    .build()
                    .expect("a pool");
                let runs: Arc<Vec<AtomicUsize>> =
                    Arc::new((0..RECORDS).map(|_| AtomicUsize::new(0)).collect());
                let most = pool.install(|| {
                    let busy = Arc::new((Mutex::new(0usize), Condvar::new()));
                    let mut most = 0;
                    for i in 0..RECORDS {
                        super::wait_for_records(&busy, |n| n < BOUND);
                        let mut n = busy.0.lock().unwrap_or_else(|e| e.into_inner());
                        *n += 1;
                        most = most.max(*n);
                        drop(n);
                        let (busy, runs) = (Arc::clone(&busy), Arc::clone(&runs));
                        rayon::spawn(move || {
                            let s: u64 =
                                (0..1u64 << 14).into_par_iter().map(|x| x ^ i as u64).sum();
                            std::hint::black_box(s);
                            runs[i].fetch_add(1, Ordering::Relaxed);
                            *busy.0.lock().unwrap_or_else(|e| e.into_inner()) -= 1;
                            busy.1.notify_all();
                        });
                    }
                    super::wait_for_records(&busy, |n| n == 0);
                    most
                });
                let counts: Vec<usize> = runs.iter().map(|r| r.load(Ordering::Relaxed)).collect();
                let _ = tx.send((counts, most));
            });
            let (counts, most) = rx
                .recv_timeout(std::time::Duration::from_secs(20))
                .unwrap_or_else(|_| panic!("a pool of {width}: the wait never ended"));
            assert!(
                counts.iter().all(|&c| c == 1),
                "a pool of {width}: {counts:?}"
            );
            assert!(most <= BOUND, "a pool of {width}: {most} records at once");
        }
    }
}

#[cfg(feature = "gpu")]
#[derive(Default)]
struct LumaTap {
    /// Per frame: its index, its read-back, and the tile cores it was
    /// cropped for (`optical_restore::capture_windows`).
    #[allow(clippy::type_complexity)]
    pending: std::collections::VecDeque<(usize, strehl_gpu::PendingLuma, Vec<(usize, usize)>)>,
    /// Records running, and its signal.
    busy: std::sync::Arc<(std::sync::Mutex<usize>, std::sync::Condvar)>,
    /// The first read-back that failed in a record task.
    failed: std::sync::Arc<std::sync::Mutex<Option<String>>>,
    /// The device reads back depth energies, not luma
    /// (`GpuFold::enable_depth`), and with `check` the luma after them.
    device: bool,
    check: bool,
    /// Frames whose device energies were checked against the CPU's.
    checked: std::sync::Arc<std::sync::atomic::AtomicUsize>,
    /// Lane gate-windows: per frame, its index and the read-back of its
    /// member-1 plan (`GpuFold::member_plan_submit`).
    member: std::collections::VecDeque<(usize, strehl_gpu::PendingLuma)>,
}

#[cfg(feature = "gpu")]
impl LumaTap {
    /// Copies left in flight on the device.
    const AHEAD: usize = 2;
    /// Records at once (each holds a 60 MB luma and three blur buffers).
    /// MEASURED 2026-11-18 (`STREHL_FOLD_TRACE`): on the fold's small pool
    /// the fold thread waits about 20 ms a plane for room; on the execution
    /// pool instead, the records take the decoders' cores (decoding 625 ->
    /// 980 ms a plane) and the fold is slower. The device's own depth
    /// energies (plan stage Q6a) are the way out.
    const RECORDING: usize = 6;

    /// Hand all but the newest `keep` copies to record tasks, which wait for
    /// and read each copy themselves: the fold's thread does not touch the
    /// 60 MB (MEASURED 29 ms a plane when it did, 2026-11-18). The records
    /// are the same either way: each reads its own frame's luma.
    fn collect(&mut self, gpu: &mut strehl_gpu::GpuFold, keep: usize) -> Result<()> {
        if let Some(e) = self.failed.lock().unwrap_or_else(|e| e.into_inner()).take() {
            anyhow::bail!(e);
        }
        let planes = gpu.crop_shape().0;
        while self.member.len() > keep {
            let (index, pending) = self.member.pop_front().expect("pending member plan");
            let readback = gpu.luma_handoff(pending);
            wait_for_records(&self.busy, |n| n < Self::RECORDING);
            *self.busy.0.lock().unwrap_or_else(|e| e.into_inner()) += 1;
            let busy = std::sync::Arc::clone(&self.busy);
            let failed = std::sync::Arc::clone(&self.failed);
            rayon::spawn(move || {
                let recorded = fold_trace::time(fold_trace::Step::MemberRecord, || {
                    readback.read().and_then(|data| {
                        member_plan::record(index, &data).map_err(|e| format!("{e:#}"))
                    })
                });
                if let Err(e) = recorded {
                    failed
                        .lock()
                        .unwrap_or_else(|e| e.into_inner())
                        .get_or_insert(e);
                }
                let (count, signal) = &*busy;
                *count.lock().unwrap_or_else(|e| e.into_inner()) -= 1;
                signal.notify_all();
            });
        }
        while self.pending.len() > keep {
            let (index, pending, tiles) = self.pending.pop_front().expect("pending luma");
            let readback = gpu.luma_handoff(pending);
            wait_for_records(&self.busy, |n| n < Self::RECORDING);
            *self.busy.0.lock().unwrap_or_else(|e| e.into_inner()) += 1;
            let busy = std::sync::Arc::clone(&self.busy);
            let failed = std::sync::Arc::clone(&self.failed);
            let checked = std::sync::Arc::clone(&self.checked);
            let (device, check) = (self.device, self.check);
            let task = move || {
                let recorded = readback.read().and_then(|data| {
                    if !device {
                        depth_guide::record(index, &data);
                        return Ok(());
                    }
                    let Some((w, h)) = depth_guide::tap_size() else {
                        return Ok(());
                    };
                    let cell = depth_guide::RECORD_CELL;
                    let cells = 2 * (w / cell) * (h / cell);
                    if data.len() < cells {
                        return Err(format!("depth energies for frame {index}: short read-back"));
                    }
                    if check {
                        // `STREHL_DEPTH_CHECK=1`: the CPU's energies of the
                        // same luma, bit for bit.
                        let cpu = depth_guide::energies(&data[cells..], w, h);
                        let same = cpu
                            .iter()
                            .flatten()
                            .zip(&data[..cells])
                            .all(|(a, b)| a.to_bits() == b.to_bits())
                            && cpu.iter().map(Vec::len).sum::<usize>() == cells;
                        if !same {
                            return Err(format!(
                                "{DEPTH_CHECK_ENV}: frame {index}'s device depth energies differ \
                                 from the CPU's"
                            ));
                        }
                        checked.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    }
                    depth_guide::record_energies(index, &data[..cells])
                        .map_err(|e| e.to_string())?;
                    // The crops follow the energies (and the luma, kept
                    // with them for the check).
                    if !tiles.is_empty() {
                        let at = cells + if check { w * h } else { 0 };
                        optical_restore::capture(index, &tiles, &data[at..], planes)
                            .map_err(|e| e.to_string())?;
                    }
                    Ok(())
                });
                if let Err(e) = recorded {
                    failed
                        .lock()
                        .unwrap_or_else(|e| e.into_inner())
                        .get_or_insert(e);
                }
                let (count, signal) = &*busy;
                *count.lock().unwrap_or_else(|e| e.into_inner()) -= 1;
                signal.notify_all();
            };
            rayon::spawn(task);
        }
        Ok(())
    }

    /// Record every frame still pending and wait for all records.
    fn finish(&mut self, gpu: &mut strehl_gpu::GpuFold) -> Result<()> {
        self.collect(gpu, 0)?;
        wait_for_records(&self.busy, |n| n == 0);
        if let Some(e) = self.failed.lock().unwrap_or_else(|e| e.into_inner()).take() {
            anyhow::bail!(e);
        }
        if self.check {
            eprintln!(
                "depth energies  : {} frames' device energies equal the CPU's bit for bit \
                 ({DEPTH_CHECK_ENV})",
                self.checked.swap(0, std::sync::atomic::Ordering::Relaxed)
            );
        }
        Ok(())
    }
}

/// Threads of the execution pool while the GPU prepares and folds frames.
const GPU_PREP_FOLD_THREADS: usize = 8;

/// Planes of the main pass read during the preview's tail: what the readers'
/// hand-off holds (`STREHL_READ_AHEAD_MB`, 3 GB, about twelve four-shot
/// planes at 61 MP).
const MAIN_READ_AHEAD_PLANES: usize = 12;

/// `STREHL_FOLD_POOL_THREADS`: the GPU fold's pool size (1..=256, at most the
/// render's workers). Scheduling only.
pub const FOLD_POOL_ENV: &str = "STREHL_FOLD_POOL_THREADS";

/// `STREHL_DEPTH_DEVICE=off`: measure the depth energies of a GPU-prepared
/// fold on the CPU from read-back luma, as before plan stage Q6a. The same
/// energies either way.
pub const DEPTH_DEVICE_ENV: &str = "STREHL_DEPTH_DEVICE";

/// `STREHL_DEPTH_CHECK=1`: read the luma back beside the device's depth
/// energies and fail unless the CPU's energies of it are bit-identical.
pub const DEPTH_CHECK_ENV: &str = "STREHL_DEPTH_CHECK";

/// End a canonical chunk folded on the device into the selected accumulator:
/// read its totals into a new merge (the first chunk) or absorb them into
/// `merged` (`absorb_chunk`, the same arithmetic as `absorb`), then move what
/// the host-side `counter` holds (frame counts, and the null windows the
/// device does not accumulate). Without device preparation the null windows
/// are accumulated in the counter and travel with the counts.
#[cfg(feature = "gpu")]
fn finish_device_chunk(
    gpu: &mut strehl_gpu::GpuFold,
    counter: &BandMerge,
    merged: &mut Option<BandMerge>,
    g: PlaneGeometry,
) -> Result<()> {
    let device_null = gpu.null_levels();
    let first = merged.is_none();
    let total = match merged.as_mut() {
        Some(total) => {
            gpu.absorb_chunk(total).map_err(anyhow::Error::msg)?;
            total
        }
        None => {
            let mut total = BandMerge::new(
                g.width,
                g.height,
                colour_carry::band_planes(),
                counter.config(),
            );
            gpu.finish_chunk(&mut total).map_err(anyhow::Error::msg)?;
            merged.insert(total)
        }
    };
    total.absorb_external_remainder(counter, &device_null, first);
    Ok(())
}

/// `STREHL_DEVICE_FINISH=off`: read every total of a GPU fold back and
/// finish on the CPU, as before round-3 plan R2. The same planes either way.
pub const DEVICE_FINISH_ENV: &str = "STREHL_DEVICE_FINISH";

/// `STREHL_FINISH_CHECK=1`: also read every total back, finish on the CPU and
/// fail unless the device's planes (each half-stack's and the stack's) and the
/// ensemble report are bit-identical.
pub const FINISH_CHECK_ENV: &str = "STREHL_FINISH_CHECK";

/// A switch's raw value: `None` when unset; an error when it is not Unicode
/// (which no accepted value is), so the strict parsers below see every value.
pub(crate) fn env_switch(name: &str) -> Result<Option<String>> {
    match std::env::var(name) {
        Ok(v) => Ok(Some(v)),
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(name.to_string()),
    }
}

fn finish_check() -> Result<bool> {
    finish_check_from(env_switch(FINISH_CHECK_ENV)?.as_deref())
}

/// [`FINISH_CHECK_ENV`]: `1` checks; unset, empty, `0` or `off` do not;
/// anything else is refused rather than read as "no check" (review item I4).
fn finish_check_from(v: Option<&str>) -> Result<bool> {
    match v.map(str::trim) {
        None | Some("" | "0" | "off") => Ok(false),
        Some("1") => Ok(true),
        Some(other) => anyhow::bail!("{FINISH_CHECK_ENV}={other:?} is not 1 or 0"),
    }
}

/// [`DEVICE_FINISH_ENV`] asks for the CPU finish: `off` (any case) does;
/// unset, empty, `on` or `1` keep the device finish; anything else is refused
/// rather than read as the default (review item I4).
fn device_finish_off_from(v: Option<&str>) -> Result<bool> {
    match v.map(str::trim) {
        None | Some("" | "on" | "1") => Ok(false),
        Some(off) if off.eq_ignore_ascii_case("off") => Ok(true),
        Some(other) => anyhow::bail!("{DEVICE_FINISH_ENV}={other:?} is not on or off"),
    }
}

/// Whether a pass's merge is finished on the device (round-3 plan R2): a GPU
/// fold with no region repair (which finishes merges of its own on the CPU).
fn device_finish_wanted(gpu_active: bool, repairs: &region_repair::Repairs) -> Result<bool> {
    let off = device_finish_off_from(env_switch(DEVICE_FINISH_ENV)?.as_deref())?;
    Ok(gpu_active && !repairs.active() && !off)
}

/// The GPU that holds a device-finish pass's totals after its fold.
#[cfg(feature = "gpu")]
type FinishDevice = strehl_gpu::GpuFold;
#[cfg(not(feature = "gpu"))]
enum FinishDevice {}

/// The worker's GPU, when its pass is finished on the device.
fn take_finish_device(worker: &mut BandWorker) -> Option<FinishDevice> {
    #[cfg(feature = "gpu")]
    if worker.device_finish.is_some() {
        return worker.gpu.take();
    }
    let _ = worker;
    None
}

/// An empty merge to stand where `merge` is taken away.
fn no_merge(merge: &BandMerge) -> BandMerge {
    BandMerge::new(1, 1, merge.planes(), MergeConfig::default())
}

/// `merge`'s planes, finished on the device from accumulator `acc` with the
/// host's `plan` ([`strehl_gpu::GpuFold::finish_planes`]).
fn device_finish(
    device: &mut FinishDevice,
    acc: usize,
    plan: &strehl_core::pyramid::FinishPlan,
) -> Result<Vec<Vec<f32>>> {
    #[cfg(feature = "gpu")]
    {
        device.select_accumulator(acc);
        device.finish_planes(plan).map_err(|e| anyhow::anyhow!(e))
    }
    #[cfg(not(feature = "gpu"))]
    {
        let _ = (acc, plan);
        match *device {}
    }
}

/// [`BandMerge::share_relative_evidence`] of the device's two half-stacks,
/// before either is finished; nothing without the rule.
fn device_share_evidence(device: &mut FinishDevice) -> Result<()> {
    #[cfg(feature = "gpu")]
    {
        device
            .share_relative_evidence()
            .map_err(|e| anyhow::anyhow!(e))
    }
    #[cfg(not(feature = "gpu"))]
    match *device {}
}

/// The second half-stack's device totals absorbed into the first's.
fn device_absorb(device: &mut FinishDevice) -> Result<()> {
    #[cfg(feature = "gpu")]
    {
        device
            .absorb_second_accumulator()
            .map_err(|e| anyhow::anyhow!(e))
    }
    #[cfg(not(feature = "gpu"))]
    match *device {}
}

/// A host merge with every total of accumulator `acc`, as
/// [`finish_device_chunk`] reads a first chunk, counted as `partial` (a
/// [`BandMerge::new_device_finish`] merge of the same accumulator).
fn host_merge(
    device: &mut FinishDevice,
    acc: usize,
    partial: &BandMerge,
    g: PlaneGeometry,
) -> Result<BandMerge> {
    #[cfg(feature = "gpu")]
    {
        let mut full = BandMerge::new(
            g.width,
            g.height,
            colour_carry::band_planes(),
            partial.config(),
        );
        device.select_accumulator(acc);
        device.finish_chunk(&mut full).map_err(anyhow::Error::msg)?;
        full.absorb_external_remainder(partial, &device.null_levels(), true);
        Ok(full)
    }
    #[cfg(not(feature = "gpu"))]
    {
        let _ = (acc, partial, g);
        match *device {}
    }
}

/// `STREHL_FINISH_CHECK`: fail unless two sets of planes are the same bits.
fn same_planes(cpu: &[Vec<f32>], device: &[Vec<f32>], what: &str) -> Result<()> {
    ensure!(
        cpu.len() == device.len(),
        "{FINISH_CHECK_ENV}: {what}: {} planes on the CPU, {} on the device",
        cpu.len(),
        device.len()
    );
    for (c, (a, b)) in cpu.iter().zip(device).enumerate() {
        let differ = a
            .iter()
            .zip(b)
            .filter(|(x, y)| x.to_bits() != y.to_bits())
            .count();
        ensure!(
            a.len() == b.len() && differ == 0,
            "{FINISH_CHECK_ENV}: {what}: plane {c} differs at {differ} of {} pixels",
            a.len()
        );
    }
    Ok(())
}

/// [`finish_device_chunk`] for a pass finished on the device (round-3 plan
/// R2): the pass's only chunk is read into a [`BandMerge::new_device_finish`]
/// merge, which holds what the host computes of the finish (and, with
/// `green_view`, the totals the desktop's accumulator view reads); the rest
/// stays on the device for [`device_finish`].
#[cfg(feature = "gpu")]
fn finish_device_chunk_partial(
    gpu: &mut strehl_gpu::GpuFold,
    counter: &BandMerge,
    merged: &mut Option<BandMerge>,
    g: PlaneGeometry,
    green_view: bool,
) -> Result<()> {
    assert!(merged.is_none(), "a chunk is read into a new merge");
    let mut total = BandMerge::new_device_finish(
        g.width,
        g.height,
        colour_carry::band_planes(),
        counter.config(),
        green_view,
    );
    gpu.finish_chunk_partial(&mut total)
        .map_err(anyhow::Error::msg)?;
    total.absorb_external_remainder(counter, &gpu.null_levels(), true);
    *merged = Some(total);
    Ok(())
}

/// Why the GPU cannot also prepare frames for this render, or `None`.
///
/// Preparation on the device reproduces the default full-resolution route
/// only: Catmull-Rom, Malvar, no defect correction, an integral black level
/// (the probe's exact mean), the probe's ordinary measurement, and no research
/// consumer compiled in. `STREHL_GPU_PREP=off` keeps preparation on the CPU.
fn gpu_prep_refusal(
    warps: Option<&WarpMap>,
    defect: bool,
    levels: Levels,
) -> Result<Option<&'static str>> {
    if gpu_prep_off_from(env_switch(GPU_PREP_ENV)?.as_deref())? {
        return Ok(Some("STREHL_GPU_PREP=off"));
    }
    Ok(gpu_prep_refusal_of_route(warps, defect, levels))
}

/// [`GPU_PREP_ENV`] keeps preparation on the CPU: `off` does; unset, empty,
/// `on` or `1` let the device prepare; anything else is refused rather than
/// read as the default (review item I4).
fn gpu_prep_off_from(v: Option<&str>) -> Result<bool> {
    match v.map(str::trim) {
        None | Some("" | "on" | "1") => Ok(false),
        Some("off") => Ok(true),
        Some(other) => anyhow::bail!("{GPU_PREP_ENV}={other:?} is not on or off"),
    }
}

/// [`gpu_prep_refusal`] for everything but the switch itself.
fn gpu_prep_refusal_of_route(
    warps: Option<&WarpMap>,
    defect: bool,
    levels: Levels,
) -> Option<&'static str> {
    // Pixel-shift groups are assembled on the device (`assemble`) and the
    // carried channels gathered there; these are what it does not mirror.
    if self_flat::mode().map_or(true, |m| m != self_flat::Mode::Off) {
        return Some("a self-built flat field is applied on the CPU");
    }
    if colour_components::mode().map_or(true, |m| m != colour_components::Mode::Off) {
        return Some("lateral colour by component is gathered on the CPU");
    }
    if optical_restore::active() && !depth_guide::tap_active() {
        // The pre-pass route keeps the reference tiles as the fold passes,
        // from planes the device does not hand back.
        return Some("the optical restoration's depth is measured by the pre-pass");
    }
    if cfg!(any(
        feature = "native-direct-planes",
        feature = "research-lens-warp",
        feature = "direct-cfa-gather",
        feature = "native-green-cue",
        feature = "native-boundary-radiance",
        feature = "native-signed-black",
        feature = "native-sensor-transfer"
    )) {
        return Some("a research consumer is compiled in");
    }
    if warps.is_some_and(|m| m.resampler() != Resampler::CatmullRom) {
        return Some("the resampler is not Catmull-Rom");
    }
    if warps.is_some() && !align_cmd::fullres_gather_enabled() {
        return Some("the plane gather is selected");
    }
    if strehl_core::demosaic::uses_directional() {
        return Some("the directional demosaic is selected");
    }
    if defect {
        return Some("defect correction is on");
    }
    if levels.black.fract() != 0.0 {
        return Some("the black level is not integral");
    }
    if std::env::var(gatefloor::GATE_FLOOR_ENV).is_ok_and(|v| v.eq_ignore_ascii_case("debug")) {
        return Some("the gate floor's debug null is on");
    }
    None
}

/// `STREHL_GPU_PREP=off` keeps frame preparation on the CPU while the GPU folds.
pub const GPU_PREP_ENV: &str = "STREHL_GPU_PREP";

/// `STREHL_GPU_FOLD`: `on` folds on the GPU (feature `gpu`) and refuses to run
/// if it cannot; `auto`, or unset, folds on the GPU when an eligible device
/// and configuration exist and the device passes its self-test
/// (`strehl_gpu::self_test`, kept per adapter, driver and shader), and
/// otherwise on the CPU, saying which and why; `off` folds on the CPU. Every
/// choice produces identical pixels.
pub const GPU_FOLD_ENV: &str = "STREHL_GPU_FOLD";

#[derive(Clone, Copy, PartialEq, Eq)]
enum GpuFoldRequest {
    Off,
    Auto,
    On,
}

/// Whether the device folds bit for bit as the CPU does
/// (`strehl_gpu::self_test`), recorded in `cache_root()/gpu/` per adapter,
/// driver and shader; and, for a fold with the rule of relative evidence, that
/// it folds the rule so too, recorded apart.
#[cfg(feature = "gpu")]
fn gpu_self_test(relative: bool) -> std::result::Result<(), String> {
    let dir = align_cmd::cache_root().join("gpu");
    strehl_gpu::set_pipeline_cache_dir(dir.clone());
    device_test(DeviceTest::Fold, &dir)?;
    if relative {
        device_test(DeviceTest::Relative, &dir)?;
    }
    Ok(())
}

/// One of the tests [`gpu_self_test`] asks for.
#[cfg(feature = "gpu")]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum DeviceTest {
    Fold,
    Relative,
}

#[cfg(feature = "gpu")]
fn device_test(test: DeviceTest, dir: &Path) -> std::result::Result<(), String> {
    #[cfg(test)]
    if let Some(answer) = coarse_evidence::made_device(test) {
        return answer;
    }
    match test {
        DeviceTest::Fold => strehl_gpu::self_test(Some(dir)),
        DeviceTest::Relative => strehl_gpu::self_test_relative(Some(dir)),
    }
}

#[cfg(not(feature = "gpu"))]
fn gpu_self_test(_relative: bool) -> std::result::Result<(), String> {
    Err("this engine was built without the `gpu` feature".into())
}

fn gpu_fold_requested() -> Result<GpuFoldRequest> {
    match std::env::var(GPU_FOLD_ENV) {
        // The GPU route by default (round-2 plan stage Q0, owner's decision
        // 2026-11-18), behind the device's self-test.
        Err(std::env::VarError::NotPresent) => Ok(GpuFoldRequest::Auto),
        Err(e) => Err(e).context(GPU_FOLD_ENV),
        Ok(v) => match v.trim() {
            "off" | "0" => Ok(GpuFoldRequest::Off),
            "" | "auto" => Ok(GpuFoldRequest::Auto),
            "on" | "1" => Ok(GpuFoldRequest::On),
            other => anyhow::bail!("{GPU_FOLD_ENV}={other:?} is not on, auto or off"),
        },
    }
}

/// Report the stages an external fold passes through, so the desktop's
/// per-frame progress keeps moving. The fold's per-plane admission maps come
/// back separately, a frame or two later ([`emit_gpu_support`]); the float
/// band surfaces are not produced: the GPU does not hand full-resolution
/// fields back.
#[cfg(feature = "gpu")]
fn gpu_fold_phases(tap: &crate::ui_progress::FrameTap<'_>, levels: usize) {
    use strehl_core::pyramid::{FoldPhase, MergeObserver};
    tap.phase(FoldPhase::PyramidStarted);
    tap.phase(FoldPhase::PyramidReady);
    for k in 0..levels {
        tap.phase(FoldPhase::FoldStarted(k));
        tap.phase(FoldPhase::FoldFinished(k));
    }
}

/// Hand the GPU fold's finished admission maps to the desktop observer
/// (`GpuFold::enable_support`): without waiting for the device, or with
/// `wait` every fold's (at a chunk's end, before its totals are read). An
/// observer never fails a render: a read-back error turns the maps off for
/// the rest of it and says so.
#[cfg(feature = "gpu")]
fn emit_gpu_support(
    gpu: &mut strehl_gpu::GpuFold,
    progress: &crate::ui_progress::Progress,
    sizes: &[strehl_core::pyramid::LevelSize],
    wait: bool,
) {
    match fold_trace::time(fold_trace::Step::Evidence, || gpu.collect_support(wait)) {
        Ok(maps) => {
            fold_trace::time(fold_trace::Step::Evidence, || {
                for frame in maps {
                    progress.gpu_support(frame.tag, &frame.levels, sizes);
                }
            });
        }
        Err(why) => {
            gpu.disable_support();
            eprintln!("evidence file   : the GPU fold's admission maps stopped ({why})");
        }
    }
}

/// The GPU fold's admission maps for the desktop, when it observes: the
/// lattice of every level, as the CPU observer samples it.
#[cfg(feature = "gpu")]
fn enable_gpu_support(worker: &mut BandWorker, progress: &crate::ui_progress::Progress) {
    if progress.observer().is_none() {
        return;
    }
    let lattices: Vec<(usize, usize)> = worker
        .merge
        .sizes()
        .iter()
        .map(|&size| {
            let [w, h] = crate::ui_progress::lattice(size);
            (w, h)
        })
        .collect();
    if let Some(gpu) = worker.gpu.as_mut()
        && let Err(why) = gpu.enable_support(&lattices)
    {
        eprintln!("evidence file   : the GPU fold's admission maps are off ({why})");
    }
}

/// One decoded-CFA source shared by the fold and every confidence reread.
/// The production implementation delegates to the existing RAW decoder; the
/// test implementation supplies already-decoded fixtures, never a second merge.
trait PyramidFrameSource: Sync {
    #[cfg(feature = "research-lens-warp")]
    fn lens_pull(&self, _index: usize) -> Result<Option<&crate::lens_research::FramePull>> {
        Ok(None)
    }
    #[cfg(feature = "research-lens-warp")]
    fn lens_envelope(&self) -> Option<&serde_json::Value> {
        None
    }
    fn len(&self) -> usize;
    fn decode(&self, index: usize) -> Result<Frame>;
    /// [`Self::decode`] outside any decode-ahead plan: an extra, out-of-order
    /// read of a frame (`STREHL_AXIAL_CA`'s neighbour gathers). A planned
    /// source serves each planned index once and in order, so routing such a
    /// read through [`Self::decode`] waits forever.
    fn decode_direct(&self, index: usize) -> Result<Frame> {
        self.decode(index)
    }
    /// The other members of frame `index`'s checked pixel-shift group, once,
    /// after its [`Self::decode`]. `None` for an ordinary or demoted frame.
    fn take_measured(&self, _index: usize) -> Option<crate::align_cmd::MeasuredGroup> {
        None
    }
    /// [`Self::decode`] into the sample buffer of a frame the fold has
    /// finished with (`strehl_raw::decode_into`); the same frame either way.
    fn decode_reusing(&self, index: usize, _buffer: Vec<u16>) -> Result<Frame> {
        self.decode(index)
    }
    /// [`Self::decode`] of only the buffer rows `rows` marks, for the frame
    /// and its group (`strehl_raw::decode_rows`): the frame, and the buffer
    /// rows that hold samples (`None`: every row). A source that cannot
    /// decodes everything.
    fn decode_rows(&self, index: usize, _rows: &[bool]) -> Result<(Frame, Option<Vec<bool>>)> {
        Ok((self.decode(index)?, None))
    }
    /// The decoded frames' active-area top row and buffer height, once a
    /// frame has been decoded (for planning [`Self::decode_rows`]).
    fn buffer_layout(&self) -> Option<(usize, usize)> {
        None
    }
    /// Decode each frame on the calling thread alone (`strehl_raw::
    /// decode_serial`) from now on: for a fold whose decoders run many at
    /// once (GPU preparation). The same frames either way.
    fn decode_serially(&self, _on: bool) {}
    /// The rows [`Self::decode_rows`] decoded for frame `index`, once, for
    /// the gather's check (`WarpScratch::valid_rows`).
    fn take_valid_rows(&self, _index: usize) -> Option<std::sync::Arc<Vec<bool>>> {
        None
    }
    /// Bring frame `index`'s file into the operating system's file cache ahead
    /// of its decode (`decode_ahead`'s prefetchers). Scheduling only.
    fn prefetch(&self, _index: usize) {}
    /// Prefetch threads for this source (`decode_ahead`).
    fn prefetchers(&self) -> usize {
        decode_ahead::PREFETCHERS
    }
    /// The files frame `index` is decoded from (a pixel-shift plane's
    /// members too), for reading ahead; empty when unknown.
    fn files_of(&self, _index: usize) -> Vec<PathBuf> {
        Vec::new()
    }
    /// Hand back a frame the fold has finished with. Freeing a 66 MB buffer
    /// costs milliseconds, so a source with threads of its own frees it there
    /// rather than on the fold's critical path.
    #[cfg(feature = "gpu")]
    fn retire(&self, frame: Frame) {
        drop(frame);
    }
    #[cfg(feature = "native-green-cue")]
    fn green_cue_enabled(&self) -> bool {
        false
    }
    #[cfg(all(test, feature = "native-direct-planes"))]
    fn observe_direct_inputs(
        &self,
        _index: usize,
        _planes: &[Vec<f32>],
        _luma: &[f32],
        _beta: Option<&[f32]>,
    ) -> Result<()> {
        Ok(())
    }
    #[cfg(all(test, feature = "native-direct-planes"))]
    fn observe_direct_collapsed(&self, _planes: &[Vec<f32>]) -> Result<()> {
        Ok(())
    }
    #[cfg(feature = "native-boundary-radiance")]
    fn boundary_config(&self) -> Option<native_boundary_radiance::Configuration> {
        None
    }
    #[cfg(feature = "native-boundary-radiance")]
    fn observe_boundary(&self, _index: usize, _frame: &Frame) -> Result<()> {
        Ok(())
    }
}

struct RawPyramidSource<'a> {
    paths: &'a [PathBuf],
    #[cfg(feature = "research-lens-warp")]
    lens: Option<&'a crate::lens_research::RuntimeMap>,
    /// `STREHL_PIXEL_SHIFT=remosaic`: each focal plane's member-1 path maps
    /// to its members 2-4, and checked groups are parked here between their
    /// decode and their warp.
    groups: Option<&'a crate::pixel_shift_cmd::StackGroups>,
    /// The first decoded frame's active top row and buffer height.
    layout: std::sync::OnceLock<(usize, usize)>,
    /// [`PyramidFrameSource::decode_serially`].
    serial: std::sync::atomic::AtomicBool,
}

impl RawPyramidSource<'_> {
    fn decode_with(&self, index: usize, buffer: Option<Vec<u16>>) -> Result<Frame> {
        let path = self
            .paths
            .get(index)
            .context("Pyramid source index out of bounds")?;
        let serial = self.serial.load(std::sync::atomic::Ordering::Relaxed);
        let mut frame = fold_trace::time(fold_trace::Step::DecodeFile, || {
            if serial {
                strehl_raw::decode_serial(path, buffer)
            } else {
                match buffer {
                    Some(b) => strehl_raw::decode_into(path, b),
                    None => strehl_raw::decode(path),
                }
            }
        })?;
        let _ = self.layout.set((frame.active.y, frame.buffer_height));
        // The gather reads the frame's capture identity (its lateral-colour
        // profile); read it here, on the decoding thread, once per file.
        let _ = fold_trace::time(fold_trace::Step::Identity, || {
            strehl_raw::identity_cached(path)
        });
        if let Some(groups) = self.groups {
            fold_trace::time(fold_trace::Step::Group, || {
                groups.prepare_with(index, path, &frame, serial)?;
                // Plan P2 (`STREHL_SITE_HITS`): single-frame photosite hits
                // of a parked group repaired, before anything gathers it
                // (nothing when off).
                if crate::site_hits::active()? {
                    fold_trace::time(fold_trace::Step::SiteHits, || {
                        groups.repair_hits(index, path, &mut frame, serial)
                    })?;
                }
                // Lane gate-windows: member 1 as decoded, for the
                // restoration's member-1 plan, before a refused group's
                // rebuild or fold below replaces it.
                if member_plan::enabled() && !member_plan::stored() && groups.is_demoted(index) {
                    fold_trace::time(fold_trace::Step::MemberKeep, || {
                        member_plan::park(index, frame.data.clone())
                    });
                }
                // Survey Q26: a demoted group's members into member 1
                // (`STREHL_DEMOTED_MEMBERS`; nothing when off).
                groups.fold_demoted(index, &mut frame)?;
                // Survey N11: the group rebuilt from measured positions
                // (`STREHL_PIXEL_SHIFT_ASSEMBLY`, default `refused`;
                // nothing at `gated`).
                groups.assemble_measured(index, &mut frame, serial)
            })?;
        }
        // Plan X4: this frame's highlight fusion planned here, on the
        // decoder, before the fold takes the frame and its group.
        if crate::highlight_fusion::companion_of(path).is_some() {
            let group = self.groups.and_then(|g| g.take(index));
            fold_trace::time(fold_trace::Step::Highlight, || {
                crate::highlight_fusion::warm(index, &frame, group.as_ref())
            });
            if let (Some(groups), Some(group)) = (self.groups, group) {
                groups.park(index, group);
            }
        }
        #[cfg(feature = "research-lens-warp")]
        if let Some(lens) = self.lens {
            lens.validate_frame(index, &frame)?;
        }
        #[cfg(all(test, feature = "native-direct-planes"))]
        matched_source_tests::observe_raw(index, &frame)?;
        Ok(frame)
    }
}

impl PyramidFrameSource for RawPyramidSource<'_> {
    #[cfg(feature = "research-lens-warp")]
    fn lens_pull(&self, index: usize) -> Result<Option<&crate::lens_research::FramePull>> {
        self.lens.map(|m| m.pull(index)).transpose()
    }
    #[cfg(feature = "research-lens-warp")]
    fn lens_envelope(&self) -> Option<&serde_json::Value> {
        self.lens.map(|m| m.envelope())
    }
    fn len(&self) -> usize {
        self.paths.len()
    }

    fn decode(&self, index: usize) -> Result<Frame> {
        self.decode_with(index, None)
    }

    fn take_measured(&self, index: usize) -> Option<crate::align_cmd::MeasuredGroup> {
        self.groups.and_then(|g| g.take(index))
    }

    fn decode_reusing(&self, index: usize, buffer: Vec<u16>) -> Result<Frame> {
        self.decode_with(index, Some(buffer))
    }

    /// Partial only for archives this process verified in full and groups
    /// it already measured; the decoded rows are those every member holds.
    fn decode_rows(&self, index: usize, rows: &[bool]) -> Result<(Frame, Option<Vec<bool>>)> {
        #[cfg(feature = "research-lens-warp")]
        if self.lens.is_some() {
            return Ok((self.decode(index)?, None));
        }
        let path = self
            .paths
            .get(index)
            .context("Pyramid source index out of bounds")?;
        // Survey Q26: a demoted group whose members are folded into member 1
        // is decoded whole, as the fold saw it. Plan P2
        // (`STREHL_SITE_HITS=reject`): every frame of a four-shot stack is,
        // so its hits are repaired as the fold's were.
        if self.groups.is_some() && crate::site_hits::active()? {
            return Ok((self.decode(index)?, None));
        }
        if self.groups.is_some_and(|g| g.folds_members_of(index, path)) {
            return Ok((self.decode(index)?, None));
        }
        // Survey N11: a group assembled from measured positions is rebuilt
        // over the strips these rows need, or else decoded whole.
        if let Some(groups) = self.groups
            && groups.assembles_measured(index, path)
        {
            if let Some((frame, valid)) = groups.assemble_measured_rows(index, path, rows)? {
                let _ = self.layout.set((frame.active.y, frame.buffer_height));
                return Ok((frame, Some(valid)));
            }
            return Ok((self.decode(index)?, None));
        }
        let (frame, mut valid) = strehl_raw::decode_rows(path, rows, None)?;
        if let Some(groups) = self.groups {
            let members = groups.prepare_rows(index, path, &frame, rows)?;
            valid = match (valid, members) {
                (Some(a), Some(b)) => Some(a.iter().zip(&b).map(|(a, b)| *a && *b).collect()),
                (a, b) => a.or(b),
            };
        }
        Ok((frame, valid))
    }

    fn buffer_layout(&self) -> Option<(usize, usize)> {
        self.layout.get().copied()
    }

    fn decode_serially(&self, on: bool) {
        self.serial.store(on, std::sync::atomic::Ordering::Relaxed);
    }

    /// Read the frame's files whole, once, and keep them for the decode
    /// (`strehl_raw_codec::preload`): the decoder then reads nothing. Under a
    /// serial decode only (decode-ahead's decoders), which is what takes them;
    /// otherwise the old cache warming, a read into a discarded buffer.
    fn prefetch(&self, index: usize) {
        use std::io::Read;
        thread_local! {
            static BUF: std::cell::RefCell<Vec<u8>> = std::cell::RefCell::new(vec![0; 4 << 20]);
        }
        let Some(path) = self.paths.get(index) else {
            return;
        };
        let keep = self.serial.load(std::sync::atomic::Ordering::Relaxed);
        // A pixel-shift plane's other members too: the decode reads them
        // right after member 1 (`StackGroups::prepare`).
        let members = self.groups.and_then(|g| g.members_of(path));
        // Survey N11: an incomplete or other-sized group's (none when off).
        let extra = self.groups.and_then(|g| g.extra_members_of(path));
        for p in std::iter::once(path)
            .chain(members.into_iter().flatten())
            .chain(extra.into_iter().flatten())
        {
            if keep {
                // Only a file its decode takes from the shelf: any other
                // (a camera RAW) would hold its room, unread, for the rest
                // of the pass (Q12 review).
                if strehl_raw::takes_preloaded(p) {
                    strehl_raw::preload::fetch(p);
                }
                continue;
            }
            let Ok(mut file) = std::fs::File::open(p) else {
                continue;
            };
            BUF.with_borrow_mut(|buf| while matches!(file.read(buf), Ok(n) if n > 0) {});
        }
    }

    fn prefetchers(&self) -> usize {
        // Four files a plane: four readers keep the disk's queue full.
        if self.groups.is_some() {
            4
        } else {
            decode_ahead::PREFETCHERS
        }
    }

    fn files_of(&self, index: usize) -> Vec<PathBuf> {
        let Some(path) = self.paths.get(index) else {
            return Vec::new();
        };
        let members = self.groups.and_then(|g| g.members_of(path));
        std::iter::once(path.clone())
            .chain(members.into_iter().flatten().cloned())
            .collect()
    }

    #[cfg(all(test, feature = "native-direct-planes"))]
    fn observe_direct_inputs(
        &self,
        index: usize,
        planes: &[Vec<f32>],
        _luma: &[f32],
        _beta: Option<&[f32]>,
    ) -> Result<()> {
        matched_source_tests::observe_planes(Some(index), planes)
    }

    #[cfg(all(test, feature = "native-direct-planes"))]
    fn observe_direct_collapsed(&self, planes: &[Vec<f32>]) -> Result<()> {
        matched_source_tests::observe_planes(None, planes)
    }
}

#[cfg(all(test, feature = "native-direct-planes"))]
pub(crate) mod matched_source_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/quality-september14/matched-source-tests.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes"))]
mod local_placement_consumer_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/quality-september14/local-placement-consumer-tests.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes"))]
pub(crate) mod phase_packed_rgb {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/phase-packed-rgb/implementation.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes"))]
pub(crate) mod green_match_rgb {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/green-match-rgb/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance"
))]
pub(crate) mod complex_wavelet_merge {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/complex-wavelet-merge/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance"
))]
pub(crate) mod all_cfa_wavelet {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/all-cfa-wavelet/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance"
))]
pub(crate) mod complete_cfa_wavelet {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/complete-cfa-wavelet/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod boundary_cfa_wavelet {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/boundary-cfa-wavelet/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod shared_source_field {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/shared-source-field/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod parallel_cfa_wavelet {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/parallel-cfa-wavelet/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod relative_blur_source_witness {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/relative-blur-evidence/source-witness.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod core_lineage {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/core-lineage/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod rb_own_guide {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/rb-own-guide/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod variance_stabilized_guide {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/variance-stabilized-guide/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod learned_band_guide {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/learned-band-guide/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod cross_scale_band_export {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/cross-scale-band-guide/independent-export.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod cross_scale_band_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/cross-scale-band-guide/full-adapter.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod common_edge_pyramid {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/common-edge-pyramid/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod rb_residual_guard {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/rb-residual-guard/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod rb_residual_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/rb-residual-full/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod through_focus_events {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/through-focus-events/source-traces.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod raw_affinity_support {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-affinity-support/implementation.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes", feature = "native-gpu-gather"))]
pub(crate) mod ca_before_mhc {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/ca-before-mhc/implementation.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes", feature = "native-gpu-gather"))]
pub(crate) mod ca_before_mhc_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/ca-before-mhc/full-implementation.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes", feature = "native-gpu-gather"))]
pub(crate) mod phase_packed_chip {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/phase-packed-chip/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod cross_scale_source_prior {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/cross-scale-source-prior/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod cross_scale_source_prior_chip {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/cross-scale-source-prior/chip-implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod full_stack_source_prior {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/full-stack-source-prior/adapter.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod real_source_contributions {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/real-source-contributions/observer.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod band_source_agreement {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/band-source-agreement/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod band_source_agreement_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/band-source-agreement/full-adapter.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod chip_shared_source_observation {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chip-shared-source-observation/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod chromatic_source_evidence {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chromatic-source-evidence/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod consistent_reconstruction {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/consistent-reconstruction/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod consistent_reconstruction_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/consistent-reconstruction/full-adapter.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod insect_color {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-26/insect-color/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod illuminant_aware_color {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/illuminant-aware-color/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod native_photometric_normalization {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-photometric-normalization/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod marigold_source_pure {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/marigold-source-pure/oracle.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod chip_focus_radiance {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chip-focus-radiance/operator.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod chip_focus_radiance_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chip-focus-radiance/full-adapter.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod chip_focus_intercept {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chip-focus-intercept/operator.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod chip_focus_intercept_full {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/chip-focus-intercept/full-adapter.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-correction-variance",
    feature = "native-gpu-gather",
    feature = "native-direct-planes"
))]
mod optical_support_veto {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/optical-support-veto/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod native_coherent_estimator {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-coherent-estimator/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
pub(crate) mod highlight_rendering_replay {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/highlight-rendering/merge-replay.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance"
))]
pub(crate) mod donor_consistency {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/donor-consistency/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance"
))]
pub(crate) mod fine_support_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/fine-support-guidance/measure.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance"
))]
pub(crate) mod fine_support_candidate_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/fine-support-guidance/candidate-adapter.rs"
    ));
}

/// Frees running on helper threads ([`drop_later`]).
static DROPPING: std::sync::Mutex<Vec<std::thread::JoinHandle<()>>> =
    std::sync::Mutex::new(Vec::new());

/// Drop `value` on a helper thread: large host vectors and a device's
/// buffers take tenths of a second to free, which the tail need not wait
/// for. [`wait_for_drops`] waits for them before the next fold allocates.
fn drop_later<T: Send + 'static>(value: T) {
    later(move || drop(value));
}

/// [`drop_later`] for what is let go by a call.
fn later(free: impl FnOnce() + Send + 'static) {
    let handle = std::thread::Builder::new()
        .name("strehl-free".into())
        .spawn(free);
    if let Ok(handle) = handle {
        DROPPING
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .push(handle);
    }
}

/// Wait for every [`drop_later`] so far, so a new fold's memory is not
/// allocated beside the old one's.
fn wait_for_drops() {
    let handles = std::mem::take(&mut *DROPPING.lock().unwrap_or_else(|e| e.into_inner()));
    for handle in handles {
        let _ = handle.join();
    }
}

/// The CPU fold's workspace, which only a worker without a GPU fold has.
fn cpu_workspace(fws: &mut Option<FrameWorkspace>) -> &mut FrameWorkspace {
    fws.as_mut()
        .expect("the CPU fold's workspace was released for the GPU fold")
}

impl BandWorker {
    fn new(domain: PyramidDomain, cfg: MergeConfig) -> Self {
        let geom = domain.analysis();
        let sizes = level_sizes(geom.width, geom.height, cfg.bands);
        Self {
            #[cfg(feature = "temporal-energy")]
            config: cfg,
            domain,
            merge: BandMerge::new(geom.width, geom.height, colour_carry::band_planes(), cfg),
            alt: halves_wanted()
                .then(|| BandMerge::new(geom.width, geom.height, colour_carry::band_planes(), cfg)),
            half: false,
            fws: Some(FrameWorkspace::new(&sizes, colour_carry::band_planes())),
            // Made by the first frame prepared here ([`Self::make_room`]).
            warp: WarpScratch::default(),
            planes: Vec::new(),
            luma: Vec::new(),
            var: Vec::new(),
            floor: gatefloor::enabled().then(|| gatefloor::Probe::new(domain, cfg.bands)),
            beta: Vec::new(),
            beta_sum: Vec::new(),
            beta_n: 0,
            #[cfg(feature = "native-green-cue")]
            green_cue: None,
            #[cfg(feature = "gpu")]
            gpu: None,
            gpu_prep: false,
            device_finish: None,
            chunk_acc: 0,
            check_merged: None,
            finish_check: false,
            #[cfg(feature = "gpu")]
            luma_tap: LumaTap::default(),
            seen: None,
            again: false,
        }
    }

    /// The buffers a frame is prepared into, when this worker prepares its
    /// frames itself. A fold whose frames are prepared ahead in slots
    /// ([`FramePrep`]) never asks for them; it used to reserve them beside
    /// the slots' for the whole fold (16 floats a site, 1 GB at 61 MP).
    fn make_room(&mut self) {
        let px = self.domain.analysis().pixels();
        if self.luma.len() != px {
            // The warp is deliberately still evaluated on the original plane.
            // Only its prepared outputs become compact.
            self.warp = WarpScratch::new(self.domain.full);
            self.planes = (0..colour_carry::band_planes())
                .map(|_| vec![0.0; px])
                .collect();
            self.luma = vec![0.0; px];
            self.var = vec![0.0; px];
        }
    }

    /// [`Self::new`] for a fold an external executor will hold: the merges'
    /// totals are never allocated (`BandMerge::new_released`), nor the CPU
    /// fold's workspace, nor, when `device_prep`, the CPU's preparation
    /// buffers. The state [`Self::try_gpu`] leaves a [`Self::new`] worker in,
    /// without allocating and zeroing several gigabytes first.
    fn new_external(domain: PyramidDomain, cfg: MergeConfig, device_prep: bool) -> Self {
        let geom = domain.analysis();
        let px = geom.pixels();
        let band_planes = colour_carry::band_planes();
        Self {
            #[cfg(feature = "temporal-energy")]
            config: cfg,
            domain,
            merge: BandMerge::new_released(geom.width, geom.height, band_planes, cfg),
            alt: halves_wanted()
                .then(|| BandMerge::new_released(geom.width, geom.height, band_planes, cfg)),
            half: false,
            fws: None,
            warp: if device_prep {
                WarpScratch::default()
            } else {
                WarpScratch::new(domain.full)
            },
            planes: if device_prep {
                Vec::new()
            } else {
                (0..band_planes).map(|_| vec![0.0; px]).collect()
            },
            luma: if device_prep {
                Vec::new()
            } else {
                vec![0.0; px]
            },
            var: if device_prep {
                Vec::new()
            } else {
                vec![0.0; px]
            },
            floor: gatefloor::enabled().then(|| gatefloor::Probe::new(domain, cfg.bands)),
            beta: Vec::new(),
            beta_sum: Vec::new(),
            beta_n: 0,
            #[cfg(feature = "native-green-cue")]
            green_cue: None,
            #[cfg(feature = "gpu")]
            gpu: None,
            gpu_prep: false,
            device_finish: None,
            chunk_acc: 0,
            check_merged: None,
            finish_check: false,
            #[cfg(feature = "gpu")]
            luma_tap: LumaTap::default(),
            seen: None,
            again: false,
        }
    }

    /// The worker for this render with its fold route decided: a GPU fold
    /// when `STREHL_GPU_FOLD` asks for one and it attaches, built without
    /// the host state it would only free ([`Self::new_external`]); otherwise
    /// the CPU fold's worker. Returns the banner line of the decision.
    fn for_route(
        domain: PyramidDomain,
        cfg: MergeConfig,
        temporal_active: bool,
        prep: Option<&'static str>,
    ) -> Result<(Self, String)> {
        wait_for_drops();
        let request = gpu_fold_requested()?;
        let may_attach = cfg!(feature = "gpu")
            && request != GpuFoldRequest::Off
            && gpu_lost::forced_cpu().is_none()
            && !temporal_active
            && depth_guide::active().is_none()
            && BandMerge::new_released_refusal(cfg).is_none();
        if may_attach {
            // Compiled pipelines survive between processes (scheduling only).
            #[cfg(feature = "gpu")]
            strehl_gpu::set_pipeline_cache_dir(align_cmd::cache_root().join("gpu"));
            let mut lean = Self::new_external(domain, cfg, prep.is_none());
            let line = lean.attach_gpu(temporal_active, prep)?;
            if lean.gpu_active() {
                return Ok((lean, line));
            }
            // `auto` found no eligible device: the CPU fold, fully built.
            return Ok((Self::new(domain, cfg), line));
        }
        let mut worker = Self::new(domain, cfg);
        let line = worker.attach_gpu(temporal_active, prep)?;
        Ok((worker, line))
    }

    /// Attach the GPU fold if `STREHL_GPU_FOLD` asks for it; returns the
    /// banner line describing the decision.
    fn attach_gpu(&mut self, temporal_active: bool, prep: Option<&'static str>) -> Result<String> {
        let request = gpu_fold_requested()?;
        if request == GpuFoldRequest::Off {
            return Ok("off (CPU fold; STREHL_GPU_FOLD=on or auto folds on the GPU)".into());
        }
        // X1: after a lost device (twice, or once under STREHL_GPU_LOST=cpu)
        // the rest of the render folds on the CPU, whatever was asked.
        if let Some(why) = gpu_lost::forced_cpu() {
            return Ok(format!("off ({why}); CPU fold, identical pixels"));
        }
        let outcome = if temporal_active {
            Err("the temporal-energy fold has no GPU implementation".to_string())
        } else if depth_guide::active().is_some() {
            Err(format!(
                "{}=depth has no GPU implementation",
                depth_guide::ENV
            ))
        } else if request == GpuFoldRequest::Auto
            && let Err(why) = gpu_self_test(self.merge.config().relative_evidence.is_some())
        {
            Err(format!("the device's self-test: {why}"))
        } else {
            self.try_gpu(prep)
        };
        // X1 review: a device lost before this fold could start (between two
        // passes, or while it was being built) fails the pass, so
        // `STREHL_GPU_LOST` decides as for a loss inside one, instead of
        // `auto` folding quietly on the CPU.
        #[cfg(feature = "gpu")]
        if let Err(why) = &outcome
            && let Some(lost) = strehl_gpu::device_lost()
        {
            anyhow::bail!("the GPU fold could not start ({lost}): {why}");
        }
        match (outcome, request) {
            (Ok(line), _) => Ok(line),
            (Err(why), GpuFoldRequest::Auto) => Ok(format!("off (auto: {why}); CPU fold")),
            (Err(why), _) => anyhow::bail!("{GPU_FOLD_ENV}=on: {why}"),
        }
    }

    /// `prep_refusal` is why the GPU cannot also prepare frames, or `None`.
    #[cfg(feature = "gpu")]
    fn try_gpu(
        &mut self,
        prep_refusal: Option<&'static str>,
    ) -> std::result::Result<String, String> {
        let full = self.domain.full;
        let r = self.domain.rect;
        // X1 step 4: room on the device for this fold, before it allocates.
        let estimate = strehl_gpu::GpuFold::estimate_bytes_of(
            &self.merge,
            prep_refusal.is_none().then_some((full.width, full.height)),
            coarse_evidence::room_accumulators(self.merge.config(), self.alt.is_some()),
        )?;
        let keep = window::rect().map_or(0, |r| 4 * r[2] * r[3] * (self.merge.planes() + 1));
        gpu_lost::room_refusal(estimate + keep as u64)?;
        let gpu = match prep_refusal {
            None => strehl_gpu::GpuFold::with_window(
                &self.merge,
                (full.width, full.height),
                [r.x, r.y, r.width, r.height],
                window::rect(),
            )?,
            Some(_) => strehl_gpu::GpuFold::new(&self.merge)?,
        };
        let line = format!(
            "ON, {} ({} MB device memory); bit-identical to the CPU fold\n                  \
             preparation: {}",
            gpu.adapter,
            gpu.device_bytes() >> 20,
            match prep_refusal {
                None => "GPU (gather, probe, extraction, variance)".to_string(),
                Some(why) => format!("CPU ({why})"),
            }
        );
        let mut gpu = gpu;
        if crate::pixel_shift_cmd::assembly_requested() {
            // Room for a group's four members from the first frame on.
            gpu.reserve_members(4);
        }
        if self.alt.is_some() {
            // `STREHL_OPTICAL_RESTORE`: the other half-stack's accumulator.
            gpu.add_second_accumulator()?;
        }
        let line = if gpu.accumulators() > 1 {
            format!(
                "{line}\n                  two half-stack accumulators on the device ({} MB in all)",
                gpu.device_bytes() >> 20
            )
        } else {
            line
        };
        self.gpu_prep = prep_refusal.is_none();
        self.gpu = Some(gpu);
        // Memory the device now stands in for, never touched again: the
        // chunk's host totals (the device's are absorbed straight into the
        // retained merge, `finish_chunk`) and the CPU fold's workspace; with
        // preparation on the device, the CPU's preparation buffers too. About
        // 0.8 + 0.9 + 0.3 GB at 33 MP.
        self.merge.release_external_totals();
        if let Some(alt) = self.alt.as_mut() {
            alt.release_external_totals();
        }
        self.fws = None;
        if self.gpu_prep {
            self.warp = WarpScratch::default();
            self.planes = Vec::new();
            self.luma = Vec::new();
            self.var = Vec::new();
        }
        Ok(line)
    }

    #[cfg(not(feature = "gpu"))]
    fn try_gpu(&mut self, _prep: Option<&'static str>) -> std::result::Result<String, String> {
        Err("this engine was built without the `gpu` feature".into())
    }

    /// Decode, prepare and fold one frame with the GPU doing the preparation:
    /// [`Self::gpu_start`] then [`Self::gpu_finish`].
    #[cfg(feature = "gpu")]
    #[allow(clippy::too_many_arguments)]
    fn fold_gpu_prepared(
        &mut self,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<bool> {
        let started = self.gpu_start(source, index, levels, warps, progress)?;
        self.gpu_finish(started, noise, progress)
    }

    /// The first half of a GPU-prepared frame, the same steps and checks as
    /// `prepare_frame_into`: parity and preview skips, decode and level
    /// checks, refusal; then the frame is uploaded (and freed here) and its
    /// probe submitted without waiting. Touches no fold state, so frame
    /// `n + 1` may be started before frame `n` is finished: the device then
    /// probes the next frame while the CPU finishes this one.
    #[cfg(feature = "gpu")]
    fn gpu_start(
        &mut self,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        warps: Option<&WarpMap>,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<GpuStarted> {
        if !frame_parity_keeps(index)? || !ca_refine::preview_keeps(index) {
            return Ok(GpuStarted::Skipped(index));
        }
        if let Some(progress) = progress {
            progress.merge_step(index, "decode", None, "started");
        }
        let frame = fold_trace::time(fold_trace::Step::WaitDecode, || source.decode(index))
            .with_context(|| format!("frame {index}"))?;
        // A checked pixel-shift group's other members, parked by the decode
        // (`load_frame_impl_observed` takes them the same way).
        let measured = source.take_measured(index);
        // Lane gate-windows: member 1 as decoded, when the frame is not it.
        let member1 = member_plan::take_parked(index);
        validate_pyramid_frame(&frame, self.domain.full, index)?;
        // `STREHL_MEMBER_PLAN_CHECK=1`: the same plan on the CPU, compared
        // when the device's is recorded.
        if member_plan::active()
            && member_plan::check_requested()
            && let Some(map) = warps
            && let FrameWarp::Placed(t) = map.warp(index)?
        {
            member_plan::check_cpu(
                index,
                &frame,
                member1.clone(),
                frame_refine::adjust(index, *t),
                self.domain,
                map.resampler(),
            )?;
        }
        ensure!(
            frame.levels == levels,
            "frame {index} has levels black {} white {}, but the stack was calibrated at \
             black {} white {}",
            frame.levels.black,
            frame.levels.white,
            levels.black,
            levels.white
        );
        if let Some(progress) = progress {
            progress.merge_step(index, "decode", None, "finished");
        }
        let t = match warps {
            Some(map) => match map.warp(index)? {
                // `STREHL_REFINE_FRAMES`: the placement composed with this
                // frame's measured residual (identity when off), as the CPU.
                FrameWarp::Placed(t) => Some(frame_refine::adjust(index, *t)),
                FrameWarp::Refused(_) => {
                    if let Some(progress) = progress {
                        progress.merge_step(index, "gather", None, "skipped");
                    }
                    if let Some(m) = measured {
                        crate::pixel_shift_cmd::recycle_members(m.members);
                    }
                    source.retire(frame);
                    return Ok(GpuStarted::Skipped(index));
                }
            },
            None => None,
        };
        ensure!(
            measured.is_none() || t.is_some(),
            "pixel-shift assembly needs the aligned gather and no defect correction"
        );
        if let Some(m) = &measured {
            ensure!(
                m.members.iter().all(|f| f.levels == frame.levels
                    && f.stride == frame.stride
                    && f.active == frame.active),
                "pixel-shift members disagree in geometry or levels"
            );
        }
        // The site pulls exactly as `warp_fullres_banded` builds its sites:
        // each channel through its own lateral-colour transform.
        let (pulls, carried) = match t {
            Some(t) => {
                let ident = strehl_raw::identity_cached(&frame.path);
                let ca = strehl_core::optics::profile_for_capture_env(
                    ident.model.as_deref(),
                    ident.lens_type3,
                )?;
                let pull = |channel: strehl_core::optics::Channel| {
                    let s = strehl_core::optics::OpticalProfile::compose(ca, channel, t);
                    strehl_gpu::SitePull {
                        a: [s.a.re, s.a.im],
                        b: [s.b.re, s.b.im],
                    }
                };
                let channel_of = |ci: usize| match ci {
                    0 => strehl_core::optics::Channel::Red,
                    2 => strehl_core::optics::Channel::Blue,
                    _ => strehl_core::optics::Channel::Green,
                };
                let native = [(0, 0), (1, 0), (0, 1), (1, 1)]
                    .map(|(dx, dy)| pull(strehl_core::optics::cfa_site_channel(dx, dy)));
                let carried = colour_carry::active()
                    .then(|| align_cmd::CARRIED_SITES.map(|(_, _, ci)| pull(channel_of(ci))));
                (Some(native), carried)
            }
            None => (None, None),
        };
        let black = levels.black;
        // Plan X4: the highlight companion, its placement and ratio measured
        // on the CPU; the device weighs, gathers and blends it before luma
        // and variance.
        let fusion = match (t, warps) {
            (Some(t), Some(map))
                if crate::highlight_fusion::companion_of(&frame.path).is_some() =>
            {
                let r = self.domain.rect;
                fold_trace::time(fold_trace::Step::FoldHighlight, || {
                    crate::highlight_fusion::plan_device(crate::highlight_fusion::Inputs {
                        frame: &frame,
                        group: measured.as_ref(),
                        t,
                        placement: &|q| placement_of(map, q),
                        full: self.domain.full,
                        rect: [r.x, r.y, r.width, r.height],
                        bands: None,
                        columns: None,
                        carry: carried.is_some(),
                    })
                })?
            }
            _ => None,
        };
        let gpu = self
            .gpu
            .as_mut()
            .expect("GPU preparation without a GPU fold");
        if fusion.is_some()
            && crate::highlight_fusion::pending_tags().len() + 1 >= strehl_gpu::FUSION_TAGS
        {
            collect_fusion_counts(gpu)?;
        }
        if let Some(progress) = progress {
            progress.merge_step(index, "gather", None, "started");
        }
        fn raw_group(m: &align_cmd::MeasuredGroup) -> strehl_gpu::RawGroup<'_> {
            strehl_gpu::RawGroup {
                members: [
                    &m.members[0].data[..],
                    &m.members[1].data[..],
                    &m.members[2].data[..],
                ],
                offsets: m.offsets,
                // `measured_rows`' inverse gains and `compensate_rows`' residuals.
                inv: m.gains.map(|g| (1.0 / g) as f32),
                residuals: m
                    .residuals
                    .map(|(r, sign)| r.map(|v| [sign * v[0] as f32, sign * v[1] as f32])),
            }
        }
        let group = measured.as_ref().map(raw_group);
        let assembled = measured.is_some();
        let noise_scales = measured.as_ref().and_then(|m| m.noise_scales);
        let tag = fusion
            .as_ref()
            .map(|_| crate::highlight_fusion::next_tag(strehl_gpu::FUSION_TAGS));
        // The companion's pulls, as `warp_fullres_banded` builds a frame's,
        // through its own placement.
        let companion_pulls = match &fusion {
            Some(f) => {
                let ident = strehl_raw::identity_cached(&frame.path);
                let ca = strehl_core::optics::profile_for_capture_env(
                    ident.model.as_deref(),
                    ident.lens_type3,
                )?;
                let tc = f.companion_placement();
                let pull = |channel: strehl_core::optics::Channel| {
                    let s = strehl_core::optics::OpticalProfile::compose(ca, channel, tc);
                    strehl_gpu::SitePull {
                        a: [s.a.re, s.a.im],
                        b: [s.b.re, s.b.im],
                    }
                };
                let channel_of = |ci: usize| match ci {
                    0 => strehl_core::optics::Channel::Red,
                    2 => strehl_core::optics::Channel::Blue,
                    _ => strehl_core::optics::Channel::Green,
                };
                let native = [(0, 0), (1, 0), (0, 1), (1, 1)]
                    .map(|(dx, dy)| pull(strehl_core::optics::cfa_site_channel(dx, dy)));
                let carried = carried
                    .is_some()
                    .then(|| align_cmd::CARRIED_SITES.map(|(_, _, ci)| pull(channel_of(ci))));
                Some((native, carried))
            }
            None => None,
        };
        let base_frame = strehl_gpu::RawFrame {
            data: &frame.data,
            stride: frame.stride,
            active: [frame.active.x, frame.active.y],
            black,
            gain: align_cmd::wb_gains(&frame.wb_coeffs),
            pulls,
            carried,
            group,
        };
        let staged = fold_trace::time(fold_trace::Step::Stage, || {
            match (&fusion, tag, companion_pulls) {
                (Some(f), Some(tag), Some((native, carried_c))) => {
                    let (_, full, widen, reach, ramp, pin, companion_pin) = f.levels();
                    f.with_companion(|cm1, cgroup| {
                        gpu.stage_fused(
                            &base_frame,
                            Some(&strehl_gpu::Companion {
                                frame: strehl_gpu::RawFrame {
                                    data: &cm1.data,
                                    stride: cm1.stride,
                                    active: [cm1.active.x, cm1.active.y],
                                    black,
                                    gain: align_cmd::wb_gains(&cm1.wb_coeffs),
                                    pulls: Some(native),
                                    carried: carried_c,
                                    group: cgroup.map(raw_group),
                                },
                                key: f.companion_key(),
                                active_size: [frame.active.width, frame.active.height],
                                ratio: f.ratio(),
                                variance_ratio: f.variance_ratio(),
                                full,
                                ramp,
                                pin,
                                companion_pin,
                                widen,
                                reach,
                                tag,
                                pinned_lift: f.pinned_lift(),
                                edge_long: f.edge_long(),
                                edge_apart: f.edge_apart(),
                            }),
                        )
                    })
                    .unwrap_or_else(|| Err("the highlight companion's frames are out".into()))
                }
                _ => gpu.stage_fused(&base_frame, None),
            }
        })
        .map_err(|e| anyhow::anyhow!(e))?;
        if let (Some(f), Some(tag)) = (fusion, tag) {
            f.staged_on_device(tag);
        }
        // Lane gate-windows: the restoration's member-1 plan of this frame,
        // on the device before its fold regathers the planes.
        if member_plan::active() && t.is_some() {
            let pending = fold_trace::time(fold_trace::Step::MemberSubmit, || {
                gpu.member_plan_submit(
                    &staged,
                    member1.as_deref(),
                    member_plan::TILE,
                    member_plan::MARGIN,
                )
            })
            .map_err(|e| anyhow::anyhow!(e))?;
            self.luma_tap.member.push_back((index, pending));
        }
        drop(member1);
        // The device holds its own copy now.
        if let Some(m) = measured {
            crate::pixel_shift_cmd::recycle_members(m.members);
        }
        source.retire(frame);
        let probe = match (self.floor.as_ref(), t) {
            (Some(probe), Some(_)) => {
                let (fill, rects) = probe.external_request(f64::from(black), index)?;
                let noise = strehl_gpu::ProbeNoise {
                    seed: fill.seed,
                    level: fill.level,
                    sigma: fill.sigma,
                };
                let pending = fold_trace::time(fold_trace::Step::ProbeSubmit, || {
                    gpu.probe_submit(&staged, noise, &rects)
                })
                .map_err(|e| anyhow::anyhow!(e))?;
                Some((pending, rects))
            }
            _ => None,
        };
        Ok(GpuStarted::Ready {
            index,
            staged,
            probe,
            assembled,
            noise_scales,
        })
    }

    /// The second half: collect the probe, set the floor, fold, add the
    /// ensemble null. Frames must be finished in the order they were started.
    #[cfg(feature = "gpu")]
    fn gpu_finish(
        &mut self,
        started: GpuStarted,
        noise: &NoiseModel,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<bool> {
        self.beta.clear();
        if let Some(p) = self.floor.as_mut() {
            p.invalidate();
        }
        let GpuStarted::Ready {
            index,
            staged,
            probe,
            assembled,
            noise_scales,
        } = started
        else {
            return Ok(false);
        };
        let gpu = self
            .gpu
            .as_mut()
            .expect("GPU preparation without a GPU fold");
        if let (Some(floor), Some((pending, rects))) = (self.floor.as_mut(), probe) {
            let out = fold_trace::time(fold_trace::Step::ProbeCollect, || {
                gpu.probe_collect(pending)
            })
            .map_err(|e| anyhow::anyhow!(e))?;
            floor.external_accept(&rects, &out.sums)?;
            self.beta
                .extend(floor.last().iter().copied().take_while(|b| b.is_finite()));
        }
        let frame_beta = (!self.beta.is_empty()).then_some(self.beta.as_slice());
        if let Some(b) = frame_beta {
            if self.beta_sum.len() < b.len() {
                self.beta_sum.resize(b.len(), 0.0);
            }
            for (acc, v) in self.beta_sum.iter_mut().zip(b) {
                *acc += f64::from(*v);
            }
            self.beta_n += 1;
        }
        // `STREHL_DEMOTED_NOISE` (default off: `None`, the stack's model):
        // this plane's own noise in the one injected model, as the CPU fold.
        let frame_noise = crate::demoted_noise::frame_model(noise, index, assembled, noise_scales);
        let noise = frame_noise.as_ref().unwrap_or(noise);
        let (g1, g2) = (noise.plane(CfaPlane::G1), noise.plane(CfaPlane::G2));
        let green = strehl_gpu::GreenNoise {
            gain: [g1.gain_dn_per_e, g2.gain_dn_per_e],
            read_dn: [
                g1.read_noise_e * g1.gain_dn_per_e,
                g2.read_noise_e * g2.gain_dn_per_e,
            ],
        };
        // `STREHL_OPTICAL_RESTORE`: this frame's half-stack, as `fold_observed`
        // brackets the CPU add -- its counting merge in `self.merge`, its
        // totals in the device's accumulator of the same half.
        self.swap_half();
        let target = self.fold_accumulator();
        let gpu = self
            .gpu
            .as_mut()
            .expect("GPU preparation without a GPU fold");
        gpu.select_accumulator(target);
        // The ensemble null is accumulated on the device from the probe's
        // packed bands; here it is only counted, exactly where
        // `add_null_windows` would count it. Null windows and the fold share no
        // state, so their order is free (the CPU path adds the null first).
        let units = self
            .floor
            .as_ref()
            .and_then(|p| p.null_floor())
            .map(|(beta, var)| self.merge.note_external_null_frame(&beta, var));
        let frame_beta = (!self.beta.is_empty()).then_some(self.beta.as_slice());
        gpu.tag_support(index);
        if let Some(seen) = self.seen.as_mut() {
            gpu.number_next(usize::from(self.again), index);
            seen.note_on_card(index, frame_beta.unwrap_or_default());
        }
        let merge = &mut self.merge;
        let luma_tap = &mut self.luma_tap;
        let added = fold_trace::time(fold_trace::Step::Add, || {
            if depth_guide::tap_active() && !self.again {
                // The depth measurement taken during the fold reads this
                // frame's luma, copied before the fold decomposes it; with
                // the device's energies, the restoration's predicted
                // reference crops ride along (plan stage Q18).
                let mut tiles = if luma_tap.device {
                    optical_restore::capture_windows(index)
                } else {
                    Vec::new()
                };
                let side = tiles
                    .first()
                    .map_or(0, |&at| optical_restore::crop_window(at).2);
                tiles.truncate(gpu.crop_capacity(side));
                let added = if tiles.is_empty() {
                    gpu.add_staged_keeping_luma(merge, &staged, green, frame_beta, units.as_deref())
                } else {
                    let corners: Vec<(u32, u32)> = tiles
                        .iter()
                        .map(|&at| {
                            let (x, y, _) = optical_restore::crop_window(at);
                            (x as u32, y as u32)
                        })
                        .collect();
                    gpu.add_staged_keeping_luma_cropped(
                        merge,
                        &staged,
                        green,
                        frame_beta,
                        units.as_deref(),
                        &corners,
                        side as u32,
                    )
                };
                added.map(|p| luma_tap.pending.push_back((index, p, tiles)))
            } else {
                gpu.add_staged(merge, &staged, green, frame_beta, units.as_deref())
            }
        });
        self.swap_half();
        self.next_half();
        added.map_err(|e| anyhow::anyhow!(e))?;
        let gpu = self
            .gpu
            .as_mut()
            .expect("GPU preparation without a GPU fold");
        // `--keep-window`: this plane's rectangle, as the device folded it.
        if window::rect().is_some() && !self.again {
            let cut = gpu.read_window().map_err(anyhow::Error::msg)?;
            window::keep(index, &cut, &self.beta)?;
        }
        let luma_tap = &mut self.luma_tap;
        fold_trace::time(fold_trace::Step::Luma, || {
            luma_tap.collect(gpu, LumaTap::AHEAD)
        })?;
        if let Some(progress) = progress {
            progress.merge_step(index, "gather", None, "finished");
            gpu_fold_phases(
                &crate::ui_progress::FrameTap::new(progress, index, self.merge.sizes().len()),
                self.merge.sizes().len(),
            );
            emit_gpu_support(gpu, progress, self.merge.sizes(), false);
        }
        Ok(true)
    }

    /// Fold one canonical chunk's frames with GPU preparation, one frame
    /// ahead: frame `n + 1` is decoded, uploaded and probed before frame `n`
    /// is finished. Finishing stays in index order, so every fold, floor sum
    /// and null addition happens in the order the serial path uses.
    #[cfg(feature = "gpu")]
    #[allow(clippy::too_many_arguments)]
    fn fold_chunk_gpu(
        &mut self,
        source: &impl PyramidFrameSource,
        indices: std::ops::Range<usize>,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        progress: &crate::ui_progress::Progress,
    ) -> Result<usize> {
        let observer = progress.observer();
        let mut folded = 0;
        let mut pending: Option<GpuStarted> = None;
        let mut finish = |worker: &mut Self, started: GpuStarted| -> Result<()> {
            let index = started.index();
            let accepted = worker.gpu_finish(started, noise, observer)?;
            progress.frame_finished(index, accepted);
            folded += usize::from(accepted);
            Ok(())
        };
        for index in indices {
            progress.frame_started(index);
            let next = self.gpu_start(source, index, levels, warps, observer)?;
            if let Some(started) = pending.replace(next) {
                finish(self, started)?;
            }
        }
        if let Some(started) = pending {
            finish(self, started)?;
        }
        if let Some(gpu) = self.gpu.as_mut() {
            self.luma_tap.finish(gpu)?;
        }
        Ok(folded)
    }
    fn gpu_active(&self) -> bool {
        #[cfg(feature = "gpu")]
        return self.gpu.is_some();
        #[cfg(not(feature = "gpu"))]
        false
    }

    /// End a canonical chunk: absorb its totals into `merged`, the earlier
    /// chunks' retained merge, or make them `merged` if this is the first.
    /// Under a GPU fold they come straight from the device: the first chunk is
    /// read into a new merge, later ones are absorbed as they are read
    /// (`absorb_chunk`, the same arithmetic as `absorb`), so the chunk never
    /// needs host totals of its own.
    fn finish_chunk(
        &mut self,
        merged: &mut Option<BandMerge>,
        merged_alt: &mut Option<BandMerge>,
    ) -> Result<()> {
        let g = self.domain.analysis();
        // Plan X4: the fused frames' counts, before anything reports them.
        #[cfg(feature = "gpu")]
        if let Some(gpu) = self.gpu.as_mut()
            && let Err(e) = collect_fusion_counts(gpu)
        {
            eprintln!("highlights      : the device's counts could not be read: {e:#}");
        }
        // `STREHL_GPU_PROFILE`: the chunk's per-kernel device time.
        #[cfg(feature = "gpu")]
        if let Some(report) = self.gpu.as_ref().and_then(|gpu| gpu.profile_report()) {
            eprintln!("gpu profile     : {report}");
        }
        // Lane qf-pinned-auto: with the switch set, what the device's fusion
        // held (2 level-0 planes on the off path, 5 once a frame lifted).
        #[cfg(feature = "gpu")]
        if let Some(gpu) = self.gpu.as_ref()
            && !matches!(
                crate::highlight_fusion::pinned_hue(),
                Ok(crate::highlight_fusion::PinnedHue::Off)
            )
        {
            eprintln!(
                "highlights      : device fusion scratch {} level-0 planes at most (2 off path, 5 lift path)",
                gpu.fusion_planes()
            );
        }
        #[cfg(feature = "gpu")]
        if let (Some(gpu), Some(alt)) = (self.gpu.as_mut(), self.alt.as_ref()) {
            // The other half-stack's totals are in the device's second
            // accumulator; `alt` only counts its frames.
            gpu.select_accumulator(1);
            match self.device_finish {
                Some(view) => finish_device_chunk_partial(gpu, alt, merged_alt, g, view)?,
                None => finish_device_chunk(gpu, alt, merged_alt, g)?,
            }
            gpu.select_accumulator(0);
            return self.finish_chunk_main(merged);
        }
        if let Some(alt) = self.alt.as_mut() {
            match merged_alt.as_mut() {
                Some(total) => total.absorb(alt),
                None => {
                    let fresh = BandMerge::new(
                        g.width,
                        g.height,
                        colour_carry::band_planes(),
                        alt.config(),
                    );
                    *merged_alt = Some(std::mem::replace(alt, fresh));
                }
            }
        }
        self.finish_chunk_main(merged)
    }

    fn finish_chunk_main(&mut self, merged: &mut Option<BandMerge>) -> Result<()> {
        let g = self.domain.analysis();
        #[cfg(feature = "gpu")]
        if let Some(gpu) = self.gpu.as_mut() {
            gpu.select_accumulator(0);
            if self.device_finish.is_some() && self.alt.is_none() && self.finish_check {
                // The chunk read whole before the device combines it.
                gpu.select_accumulator(self.chunk_acc);
                finish_device_chunk(gpu, &self.merge, &mut self.check_merged, g)?;
                gpu.select_accumulator(0);
            }
            match self.device_finish {
                Some(view) if merged.is_none() => {
                    finish_device_chunk_partial(gpu, &self.merge, merged, g, view)?;
                    // Later chunks fold into the second accumulator.
                    self.chunk_acc = 1;
                }
                Some(view) => {
                    // A later chunk, in the second accumulator: its host part
                    // absorbed as the host absorbs a chunk, its device part
                    // into the first accumulator with the same operations.
                    gpu.select_accumulator(1);
                    let mut chunk = None;
                    finish_device_chunk_partial(gpu, &self.merge, &mut chunk, g, view)?;
                    let chunk = chunk.expect("read above");
                    merged
                        .as_mut()
                        .expect("matched above")
                        .absorb_device_finish(&chunk);
                    gpu.absorb_second_accumulator()
                        .map_err(anyhow::Error::msg)?;
                }
                None => finish_device_chunk(gpu, &self.merge, merged, g)?,
            }
            return Ok(());
        }
        match merged.as_mut() {
            Some(total) => total.absorb(&self.merge),
            None => {
                let fresh = BandMerge::new(
                    g.width,
                    g.height,
                    colour_carry::band_planes(),
                    self.merge.config(),
                );
                *merged = Some(std::mem::replace(&mut self.merge, fresh));
            }
        }
        Ok(())
    }

    /// `STREHL_OPTICAL_RESTORE`: put this frame's half-stack in `merge`
    /// (called again after the add to put it back, then [`Self::next_half`]).
    fn swap_half(&mut self) {
        if let Some(alt) = self.alt.as_mut()
            && self.half
        {
            std::mem::swap(&mut self.merge, alt);
        }
    }

    fn next_half(&mut self) {
        if self.alt.is_some() {
            self.half = !self.half;
        }
    }

    /// Restore chunk-local fold state while retaining every allocation.
    /// The device accumulator this frame folds into: its half-stack's, or the
    /// chunk's ([`Self::chunk_acc`]).
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    fn fold_accumulator(&self) -> usize {
        if self.alt.is_some() {
            usize::from(self.half)
        } else {
            self.chunk_acc
        }
    }

    fn reset_chunk(&mut self) {
        self.merge.reset_for_reuse();
        if let Some(alt) = self.alt.as_mut() {
            alt.reset_for_reuse();
        }
        self.beta_sum.fill(0.0);
        self.beta_n = 0;
    }

    /// Decode, register and fold one frame. `false` means the alignment solve
    /// refused this frame, so it was skipped rather than merged unregistered.
    #[allow(dead_code)] // Compatibility entry point for generated and feature-gated consumers.
    fn fold(
        &mut self,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    ) -> Result<bool> {
        self.fold_observed(source, index, levels, noise, warps, defect, None)
    }

    #[allow(clippy::too_many_arguments)]
    fn prepare_observed(
        &mut self,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<bool> {
        self.make_room();
        prepare_frame_into(
            PrepBuffers {
                domain: self.domain,
                warp: &mut self.warp,
                floor: self.floor.as_mut(),
                planes: &mut self.planes,
                luma: &mut self.luma,
                var: &mut self.var,
                beta: &mut self.beta,
                #[cfg(feature = "native-green-cue")]
                green_cue: &mut self.green_cue,
            },
            source,
            index,
            levels,
            noise,
            warps,
            defect,
            progress,
        )
    }

    #[allow(clippy::too_many_arguments)]
    fn fold_observed(
        &mut self,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<bool> {
        #[cfg(feature = "gpu")]
        if self.gpu_prep {
            return self.fold_gpu_prepared(source, index, levels, noise, warps, progress);
        }
        if !self.prepare_observed(source, index, levels, noise, warps, defect, progress)? {
            return Ok(false);
        }
        optical_restore::observe(index, &self.planes);
        self.swap_half();
        let added = self.fold_prepared_self(source, index, progress);
        self.swap_half();
        self.next_half();
        if matches!(added, Ok(true)) {
            glint_layer_add(index, &self.planes, &self.var, None);
            if let Some(seen) = self.seen.as_mut() {
                let planes = pits::slices(&self.planes);
                let beta = (!self.beta.is_empty()).then_some(self.beta.as_slice());
                seen.note(
                    index,
                    strehl_core::pyramid::PlaneIn {
                        planes: &planes,
                        luma: &self.luma,
                        variance: &self.var,
                        beta,
                    },
                );
            }
            let width = self.domain.analysis().width;
            window::keep_host(index, &self.planes, &self.var, width, &self.beta)?;
        }
        added
    }

    /// The add of [`Self::fold_observed`], on this worker's own prepared
    /// buffers, into `self.merge`.
    fn fold_prepared_self(
        &mut self,
        #[cfg_attr(
            not(all(test, feature = "native-direct-planes")),
            allow(unused_variables)
        )]
        source: &impl PyramidFrameSource,
        index: usize,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<bool> {
        if let Some((levels, beta, var)) = self.floor.as_ref().and_then(|p| p.null_frame()) {
            self.merge.add_null_frame(&levels, &beta, var);
        }
        let frame_beta = (!self.beta.is_empty()).then_some(self.beta.as_slice());
        if let Some(b) = frame_beta {
            if self.beta_sum.len() < b.len() {
                self.beta_sum.resize(b.len(), 0.0);
            }
            for (acc, v) in self.beta_sum.iter_mut().zip(b) {
                *acc += f64::from(*v);
            }
            self.beta_n += 1;
        }

        #[cfg(all(test, feature = "native-direct-planes"))]
        source.observe_direct_inputs(index, &self.planes, &self.luma, frame_beta)?;
        let refs: Vec<&[f32]> = self.planes.iter().map(|v| v.as_slice()).collect();
        // `STREHL_PYRAMID_WEIGHT_DUMP` only: the dump names this frame.
        self.merge.label_next_frame(index);
        if let Some(guide) = depth_guide::active() {
            self.merge.set_guide(guide, index as f32);
        }
        #[cfg(all(test, feature = "native-sensor-transfer"))]
        native_sensor_transfer::inputs(&self.planes, &self.luma, &self.var, frame_beta);
        #[cfg(feature = "native-pyramid-profile")]
        let add_phase = native_pyramid_profile::start(native_pyramid_profile::ADD);
        if let Some(fws) = self.fws.as_mut() {
            fws.next_frame();
        }
        let tap = progress.map(|progress| {
            crate::ui_progress::FrameTap::new(progress, index, self.merge.sizes().len())
        });
        #[cfg(feature = "gpu")]
        let target = self.fold_accumulator();
        #[cfg(feature = "gpu")]
        if let Some(gpu) = self.gpu.as_mut() {
            // The half-stack this frame belongs to (`swap_half`).
            gpu.select_accumulator(target);
            gpu.tag_support(index);
            gpu.add_frame(&mut self.merge, &refs, &self.var, frame_beta);
            if let (Some(tap), Some(progress)) = (tap.as_ref(), progress) {
                gpu_fold_phases(tap, self.merge.sizes().len());
                emit_gpu_support(gpu, progress, self.merge.sizes(), false);
            }
            return Ok(true);
        }
        #[cfg(feature = "native-green-cue")]
        if let Some(cue) = self.green_cue.as_ref() {
            self.merge.add_frame_with_green_cue(
                &refs,
                &self.luma,
                &self.var,
                frame_beta,
                cpu_workspace(&mut self.fws),
                cue,
            );
        } else {
            if let Some(tap) = tap.as_ref() {
                self.merge.add_frame_with_gain_observed(
                    &refs,
                    &self.luma,
                    &self.var,
                    frame_beta,
                    cpu_workspace(&mut self.fws),
                    tap,
                );
            } else {
                self.merge.add_frame_with_gain(
                    &refs,
                    &self.luma,
                    &self.var,
                    frame_beta,
                    cpu_workspace(&mut self.fws),
                );
            }
        }
        #[cfg(not(feature = "native-green-cue"))]
        if let Some(tap) = tap.as_ref() {
            self.merge.add_frame_with_gain_observed(
                &refs,
                &self.luma,
                &self.var,
                frame_beta,
                cpu_workspace(&mut self.fws),
                tap,
            );
        } else {
            self.merge.add_frame_with_gain(
                &refs,
                &self.luma,
                &self.var,
                frame_beta,
                cpu_workspace(&mut self.fws),
            );
        }
        #[cfg(feature = "native-pyramid-profile")]
        drop(add_phase);
        #[cfg(all(test, feature = "native-sensor-transfer"))]
        native_sensor_transfer::after(&self.var);
        Ok(true)
    }

    /// Fold a frame prepared by [`FramePrep::prepare`] into this worker's
    /// accumulator. Exactly the arithmetic of [`Self::fold_observed`] after its
    /// preparation step; only the buffers the inputs are read from differ.
    fn add_prepared(
        &mut self,
        prep: &FramePrep,
        index: usize,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<()> {
        optical_restore::observe(index, &prep.planes);
        self.swap_half();
        self.add_prepared_main(prep, index, progress);
        self.swap_half();
        self.next_half();
        glint_layer_add(index, &prep.planes, &prep.var, prep.glint.as_ref());
        if let Some(seen) = self.seen.as_mut() {
            seen.note(index, pits::plane_in(prep, &pits::slices(&prep.planes)));
        }
        let width = self.domain.analysis().width;
        window::keep_host(index, &prep.planes, &prep.var, width, &prep.beta)
    }

    fn add_prepared_main(
        &mut self,
        prep: &FramePrep,
        index: usize,
        progress: Option<&crate::ui_progress::Progress>,
    ) {
        if let Some((levels, beta, var)) = prep.floor.as_ref().and_then(|p| p.null_frame()) {
            self.merge.add_null_frame(&levels, &beta, var);
        }
        let frame_beta = (!prep.beta.is_empty()).then_some(prep.beta.as_slice());
        if let Some(b) = frame_beta {
            if self.beta_sum.len() < b.len() {
                self.beta_sum.resize(b.len(), 0.0);
            }
            for (acc, v) in self.beta_sum.iter_mut().zip(b) {
                *acc += f64::from(*v);
            }
            self.beta_n += 1;
        }
        let refs: Vec<&[f32]> = prep.planes.iter().map(|v| v.as_slice()).collect();
        // `STREHL_PYRAMID_WEIGHT_DUMP` only: the dump names this frame.
        self.merge.label_next_frame(index);
        if let Some(guide) = depth_guide::active() {
            self.merge.set_guide(guide, index as f32);
        }
        #[cfg(feature = "native-pyramid-profile")]
        let add_phase = native_pyramid_profile::start(native_pyramid_profile::ADD);
        if let Some(fws) = self.fws.as_mut() {
            fws.next_frame();
        }
        let tap = progress.map(|progress| {
            crate::ui_progress::FrameTap::new(progress, index, self.merge.sizes().len())
        });
        #[cfg(feature = "gpu")]
        let target = self.fold_accumulator();
        #[cfg(feature = "gpu")]
        if let Some(gpu) = self.gpu.as_mut() {
            // The half-stack this frame belongs to (`swap_half`).
            gpu.select_accumulator(target);
            gpu.tag_support(index);
            gpu.add_frame(&mut self.merge, &refs, &prep.var, frame_beta);
            if let (Some(tap), Some(progress)) = (tap.as_ref(), progress) {
                gpu_fold_phases(tap, self.merge.sizes().len());
                emit_gpu_support(gpu, progress, self.merge.sizes(), false);
            }
            return;
        }
        if let Some(tap) = tap.as_ref() {
            self.merge.add_frame_with_gain_observed(
                &refs,
                &prep.luma,
                &prep.var,
                frame_beta,
                cpu_workspace(&mut self.fws),
                tap,
            );
        } else {
            self.merge.add_frame_with_gain(
                &refs,
                &prep.luma,
                &prep.var,
                frame_beta,
                cpu_workspace(&mut self.fws),
            );
        }
        #[cfg(feature = "native-pyramid-profile")]
        drop(add_phase);
    }
}

/// The buffers one frame's preparation writes: decode, gather, floor probe,
/// luma, variance and the measured band floor. Borrowed from a [`BandWorker`]
/// on the serial path, or from a [`FramePrep`] slot when frames are prepared
/// ahead in parallel.
struct PrepBuffers<'a> {
    domain: PyramidDomain,
    warp: &'a mut WarpScratch,
    floor: Option<&'a mut gatefloor::Probe>,
    planes: &'a mut [Vec<f32>],
    luma: &'a mut [f32],
    var: &'a mut [f32],
    beta: &'a mut Vec<f32>,
    #[cfg(feature = "native-green-cue")]
    green_cue: &'a mut Option<strehl_core::pyramid::native_green_cue::Cue>,
}

/// The glint layer's add of a frame prepared on the host (`glint_layer`),
/// with its luma noise variance and the band-0 energies the depth measurement
/// recorded for it; `cells`, its weights when its preparation made them
/// (`glint_layer::frame_cells`, lane glint-ship). A no-op when the layer is
/// off.
fn glint_layer_add(
    index: usize,
    planes: &[Vec<f32>],
    var: &[f32],
    cells: Option<&glint_layer::FrameCells>,
) {
    if !glint_layer::active() {
        return;
    }
    let refs: Vec<&[f32]> = planes.iter().map(|v| v.as_slice()).collect();
    fold_trace::time(fold_trace::Step::GlintAdd, || {
        if let Some(f) = cells {
            glint_layer::add_cells(&refs, f);
        } else if let Some(f) = glint_layer::frame_cells(index, planes, var) {
            // Prepared here (the serial loop): the same weights.
            glint_layer::add_cells(&refs, &f);
        } else if let Some(e0) = depth_guide::tap_band0(index) {
            glint_layer::add(&refs, var, &e0);
        }
    });
}

/// What this render does between its fold and its master that a kept window cannot
/// repeat (`strehl window --finish`).
fn finish_beyond_a_window(opts: &MergeOptions) -> Result<Option<&'static str>> {
    Ok(if !opts.demosaic {
        Some("a picture of half size, without --demosaic")
    } else if crate::guide_tone::mode()? != crate::guide_tone::Mode::Off {
        Some("guide tone (STREHL_GUIDE_TONE)")
    } else if strehl_core::restore::gain_cap_from_env().is_some() {
        Some("the gather's restoration (STREHL_RESTORE)")
    } else if optical_restore::chroma_measured()? {
        Some("the measured chroma filter (STREHL_CHROMA_FILTER=measured)")
    } else {
        None
    })
}

/// `STREHL_FRAME_PARITY` (experiment-only): whether frame `index` is folded.
fn frame_parity_keeps(index: usize) -> Result<bool> {
    let Ok(parity) = std::env::var("STREHL_FRAME_PARITY") else {
        return Ok(true);
    };
    Ok(match parity.as_str() {
        "even" => index.is_multiple_of(2),
        "odd" => !index.is_multiple_of(2),
        other => match other
            .split_once('-')
            .map(|(a, b)| (a.parse::<usize>(), b.parse::<usize>()))
        {
            Some((Ok(a), Ok(b))) => (a..=b).contains(&index),
            _ => anyhow::bail!("STREHL_FRAME_PARITY={other:?} is not even, odd or A-B"),
        },
    })
}

/// The frames the ordinary fold will decode, in the order it asks for them:
/// every index, less those the parity experiment or a CA preview skips before
/// decoding. Used only to schedule decoding ahead; a frame missing from it is
/// still decoded on demand.
fn fold_decode_plan(frames: usize) -> Vec<usize> {
    (0..frames)
        .filter(|&i| frame_parity_keeps(i).unwrap_or(true) && ca_refine::preview_would_keep(i))
        .collect()
}

/// Prepare one frame for the band fold. A pure function of the frame and the
/// stack's fixed inputs: nothing here reads or writes the accumulator, which is
/// why preparing frames concurrently and folding them in index order produces
/// the same arithmetic as the serial loop.
#[allow(clippy::too_many_arguments)]
fn prepare_frame_into(
    b: PrepBuffers<'_>,
    source: &impl PyramidFrameSource,
    index: usize,
    levels: Levels,
    noise: &NoiseModel,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    progress: Option<&crate::ui_progress::Progress>,
) -> Result<bool> {
    let PrepBuffers {
        domain,
        warp,
        mut floor,
        planes,
        luma,
        var,
        beta,
        #[cfg(feature = "native-green-cue")]
        green_cue,
    } = b;
    beta.clear();
    if let Some(p) = floor.as_deref_mut() {
        p.invalidate();
    }
    // Experiment-only: fold every other frame under the whole stack's own
    // geometry, so two half-stack renders are pixel-aligned replicates.
    if !frame_parity_keeps(index)? {
        return Ok(false);
    }
    if !ca_refine::preview_keeps(index) {
        return Ok(false);
    }
    if !load_frame_impl_observed(
        source,
        index,
        domain,
        levels,
        warps,
        defect,
        warp,
        floor.as_deref_mut(),
        planes,
        luma,
        #[cfg(feature = "native-green-cue")]
        Some((noise, green_cue)),
        progress,
    )? {
        return Ok(false);
    }
    // A consumer of a few columns (`WarpScratch::columns`, the reference
    // tiles) reads the planes only: no luma was built, and none of what
    // follows reads the planes it reads (the axial colour, which does, is
    // never combined with it; `gather_restoration_references`).
    if warp.columns.is_some() {
        return Ok(true);
    }
    // The optical restoration's depth measurement, from this luma
    // (`STREHL_DEPTH_PASS=fused`; a no-op otherwise).
    depth_guide::record(index, luma);
    // STREHL_AXIAL_CA: red and blue from the frames where they focus. After
    // the luma is built, so the election is untouched.
    axial_colour::dump_if_requested(index, domain, planes)?;
    axial_colour::apply(source, index, domain, levels, warps, luma, planes)?;
    #[cfg(feature = "native-pyramid-profile")]
    let variance_phase = native_pyramid_profile::start(native_pyramid_profile::VARIANCE);
    // `STREHL_DEMOTED_NOISE` (default off: `None`, the stack's model): this
    // plane's own noise in the one injected model.
    let frame_noise =
        crate::demoted_noise::frame_model(noise, index, warp.assembled, warp.noise_scales);
    let noise = frame_noise.as_ref().unwrap_or(noise);
    luma_variance(luma, noise, var);
    // Plan X4: replaced greens carry the companion's noise times the ratio.
    if let Some(p) = warp.fusion.as_ref() {
        p.apply_variance(luma, var, noise);
    }
    #[cfg(feature = "native-pyramid-profile")]
    drop(variance_phase);

    // The measured floor, truncated at the first band the probe could not
    // speak for rather than skipping past it. `add_frame_with_gain` falls
    // back to the white value beyond the slice's end, so truncating is how
    // a partial measurement is expressed; substituting white *inside* the
    // slice and continuing would silently mix two noise models across
    // adjacent bands.
    if let Some(p) = floor.as_deref() {
        beta.extend(p.last().iter().copied().take_while(|b| b.is_finite()));
    }
    Ok(true)
}

/// The optical restoration's reference tiles after a fold that measured depth
/// as it went (`depth_guide::begin_tap`): each planned tile's frames are
/// prepared again by [`prepare_frame_into`], the function that prepared them
/// for the fold, and handed to `optical_restore::observe` as the fold would
/// have handed them. A few frames at a time.
///
/// Only what the crops read is redone: the gather computes just the bands of
/// rows the frame's tiles cover (`WarpScratch::bands`), and the frame and its
/// group are decoded only over the rows those bands can read
/// ([`PyramidFrameSource::decode_rows`], planned conservatively by
/// `align_cmd::fullres_source_rows`). Every value a crop takes is computed
/// as the fold computed it, from the same samples (a row-range decode equals
/// the full decode's rows), and a band that would read a row not decoded is
/// an error, after which that frame is prepared again in full. No floor
/// probe: it reads the gathered frame and writes none of the planes.
#[allow(clippy::too_many_arguments)]
fn gather_restoration_references<S: PyramidFrameSource>(
    source: &S,
    domain: PyramidDomain,
    cfg: MergeConfig,
    levels: Levels,
    noise: &NoiseModel,
    warps: Option<&WarpMap>,
    ca: Option<&strehl_core::optics::OpticalProfile>,
    workers: usize,
    pool: &rayon::ThreadPool,
) -> Result<()> {
    let started = Instant::now();
    // Crops captured during the fold (plan stage Q18) first: only the
    // planned frames no capture holds are gathered below.
    let (taken, captured) = optical_restore::use_captured();
    if captured > 0 {
        eprintln!(
            "reference crops : {taken} of the planned tiles' reference crops captured during the \
             fold ({captured} captured from the preview's prediction; {}=off gathers them all \
             again{})",
            optical_restore::CAPTURE_ENV,
            if taken == 0 {
                format!(
                    "; {} compares them below",
                    optical_restore::CAPTURE_CHECK_ENV
                )
            } else {
                String::new()
            }
        );
    }
    let plan = optical_restore::reference_windows();
    let full = domain.full;
    let bands = full.height.div_ceil(align_cmd::BAND_ROWS);
    // The axial colour rewrites the planes from the frame's luma, which a
    // column-windowed preparation does not build: whole bands then.
    let windowed = !axial_colour::is_active();
    // Per frame: the gather's bands covering its crops' rows, each band's
    // crop columns (full-plane, merged), and the buffer rows those bands can
    // read (`None`: decode everything).
    let layout = source.buffer_layout();
    type Request = (
        usize,
        Vec<bool>,
        Vec<Vec<(usize, usize)>>,
        Option<Vec<bool>>,
    );
    let mut requests: Vec<Request> = Vec::new();
    for (index, windows) in &plan {
        let mut mask = vec![false; bands];
        let mut cols: Vec<Vec<(usize, usize)>> = vec![Vec::new(); bands];
        for w in windows {
            let (a, b) = (domain.rect.y + w.rows.start, domain.rect.y + w.rows.end);
            let span = (domain.rect.x + w.cols.start, domain.rect.x + w.cols.end);
            let touched = a / align_cmd::BAND_ROWS..b.div_ceil(align_cmd::BAND_ROWS).min(bands);
            for band in touched {
                mask[band] = true;
                cols[band].push(span);
            }
        }
        for spans in &mut cols {
            spans.sort_unstable();
            let mut merged: Vec<(usize, usize)> = Vec::with_capacity(spans.len());
            for &(c0, c1) in spans.iter() {
                match merged.last_mut() {
                    Some(last) if c0 <= last.1 => last.1 = last.1.max(c1),
                    _ => merged.push((c0, c1)),
                }
            }
            *spans = merged;
        }
        let placed = warps.and_then(|map| match map.warp(*index) {
            Ok(FrameWarp::Placed(t)) => Some(frame_refine::adjust(*index, *t)),
            _ => None,
        });
        let rows = match (layout, placed) {
            (Some((ay, height)), Some(t)) => {
                let mut rows = vec![false; height];
                let mut planned = true;
                for (band, _) in mask.iter().enumerate().filter(|(_, m)| **m) {
                    let py = (
                        band * align_cmd::BAND_ROWS,
                        ((band + 1) * align_cmd::BAND_ROWS).min(full.height),
                    );
                    // Malvar's two rows, the compensation's one and a
                    // member's offset, each way, and slack.
                    match align_cmd::fullres_source_rows(t, full, ca, py, 8) {
                        Some((lo, hi)) => {
                            let first = (ay + lo).saturating_sub(8);
                            let last = (ay + hi + 8).min(height - 1);
                            rows[first..=last].fill(true);
                        }
                        None => planned = false,
                    }
                }
                planned.then_some(rows)
            }
            _ => None,
        };
        requests.push((*index, mask, cols, rows));
    }
    let partial = RowSource {
        inner: source,
        rows: requests
            .iter()
            .filter_map(|(i, _, _, rows)| rows.clone().map(|r| (*i, r)))
            .collect(),
        valid: Default::default(),
        decode_nanos: Default::default(),
    };
    let prepare_nanos = std::sync::atomic::AtomicU64::new(0);
    // `STREHL_REFERENCE_CHECK=1`: prepare every reference frame a second
    // time over whole bands and require each crop to equal the windowed
    // preparation's, bit for bit (slow; a verification, never a default).
    let check = std::env::var(REFERENCE_CHECK_ENV).is_ok_and(|v| v.trim() == "1");
    let checked = std::sync::atomic::AtomicUsize::new(0);
    // Each slot holds a frame, its group's members and every plane: about
    // 2.5 GB of committed memory at 61 MP with colour carry (MEASURED: eight
    // slots raised the render's peak by 10 GB and were no faster than four;
    // column-windowed, twelve slots raised it by 19 GB and were no faster,
    // 2026-11-18). Each slot takes the next frame as soon as it is free.
    let width = workers.clamp(1, 4);
    let mut slots: Vec<FramePrep> = (0..width.min(requests.len()))
        .map(|_| {
            let mut slot = FramePrep::new(domain, cfg);
            slot.floor = None;
            slot
        })
        .collect();
    let again = std::sync::atomic::AtomicUsize::new(0);
    let next = std::sync::atomic::AtomicUsize::new(0);
    // Plan X4: frames that share a highlight companion are prepared one after
    // the other on one slot, so it is decoded once for them and no slot
    // needs a copy of a companion another slot holds. Scheduling only: each
    // frame's preparation is a pure function of the frame (`observe` files
    // its crops by frame and tile).
    let batches: Vec<Vec<usize>> = {
        let mut by_key: std::collections::HashMap<String, usize> = std::collections::HashMap::new();
        let mut batches: Vec<Vec<usize>> = Vec::new();
        for (k, (index, ..)) in requests.iter().enumerate() {
            let key = source
                .files_of(*index)
                .first()
                .and_then(|p| crate::highlight_fusion::companion_of(p))
                .map(|r| r.key.clone());
            match key.and_then(|key| match by_key.get(&key) {
                Some(&b) => Some(b),
                None => {
                    by_key.insert(key, batches.len());
                    None
                }
            }) {
                Some(b) => batches[b].push(k),
                None => batches.push(vec![k]),
            }
        }
        batches
    };
    pool.install(|| -> Result<()> {
        slots.par_iter_mut().try_for_each(|slot| -> Result<()> {
            // This slot's next request: the rest of its batch, then the next
            // batch no slot has taken.
            let mut batch: &[usize] = &[];
            let mut take = || loop {
                if let Some((&k, rest)) = batch.split_first() {
                    batch = rest;
                    return Some(&requests[k]);
                }
                batch = &batches.get(next.fetch_add(1, std::sync::atomic::Ordering::Relaxed))?[..];
            };
            while let Some((index, mask, cols, _)) = take() {
                let index = *index;
                slot.warp.bands = Some(mask.clone());
                slot.warp.columns = windowed.then(|| cols.clone());
                let started = Instant::now();
                let fast = slot.prepare(domain, &partial, index, levels, noise, warps, None, None);
                prepare_nanos.fetch_add(
                    started.elapsed().as_nanos() as u64,
                    std::sync::atomic::Ordering::Relaxed,
                );
                if fast.is_err() || !slot.accepted {
                    // Whatever stopped it (a row the plan missed, a group not
                    // measured here), the whole frame again.
                    again.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    slot.warp.bands = None;
                    slot.warp.columns = None;
                    slot.prepare(domain, source, index, levels, noise, warps, None, None)?;
                }
                let windowed_frame = slot.warp.columns.is_some();
                slot.warp.bands = None;
                slot.warp.columns = None;
                ensure!(
                    slot.accepted,
                    "optical restoration: reference frame {index} was folded but is refused now"
                );
                if check && windowed_frame {
                    let crops = optical_restore::crops_of(index, &slot.planes);
                    slot.prepare(domain, source, index, levels, noise, warps, None, None)?;
                    ensure!(
                        slot.accepted,
                        "{REFERENCE_CHECK_ENV}: frame {index} refused in full"
                    );
                    let whole = optical_restore::crops_of(index, &slot.planes);
                    let bits = |c: &[Vec<Vec<f32>>]| -> Vec<u32> {
                        c.iter().flatten().flatten().map(|v| v.to_bits()).collect()
                    };
                    ensure!(
                        bits(&crops) == bits(&whole),
                        "{REFERENCE_CHECK_ENV}: frame {index}'s windowed crops differ from the \
                         full preparation's"
                    );
                    checked.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                }
                optical_restore::observe(index, &slot.planes);
            }
            Ok(())
        })
    })?;
    let again = again.load(std::sync::atomic::Ordering::Relaxed);
    let checked = checked.load(std::sync::atomic::Ordering::Relaxed);
    let thread_secs = |n: &std::sync::atomic::AtomicU64| {
        n.load(std::sync::atomic::Ordering::Relaxed) as f64 * 1e-9
    };
    eprintln!(
        "reference tiles : {} frames gathered again over the {} of the optical restoration's \
         in-focus tiles{}{} ({:.1} s; {:.1} slot-seconds, {:.1} of them decoding rows)",
        requests.len(),
        if windowed { "rows and columns" } else { "rows" },
        if again > 0 {
            format!(", {again} of them in full")
        } else {
            String::new()
        },
        if check {
            format!("; {checked} checked bit for bit against whole bands ({REFERENCE_CHECK_ENV})")
        } else {
            String::new()
        },
        started.elapsed().as_secs_f64(),
        thread_secs(&prepare_nanos),
        thread_secs(&partial.decode_nanos)
    );
    optical_restore::capture_verdict()?;
    let crops_checked = optical_restore::take_checked();
    if crops_checked > 0 {
        eprintln!(
            "reference crops : {crops_checked} captured crops equal the gathered ones bit for bit \
             ({})",
            optical_restore::CAPTURE_CHECK_ENV
        );
    }
    Ok(())
}

/// `STREHL_REFERENCE_CHECK=1` checks every column-windowed reference frame
/// against a whole-band preparation ([`gather_restoration_references`]).
pub const REFERENCE_CHECK_ENV: &str = "STREHL_REFERENCE_CHECK";

/// A source decoding only the planned rows of the frames it has a plan for
/// ([`gather_restoration_references`]), and everything else in full.
struct RowSource<'a, S: PyramidFrameSource> {
    inner: &'a S,
    rows: std::collections::HashMap<usize, Vec<bool>>,
    valid: std::sync::Mutex<std::collections::HashMap<usize, std::sync::Arc<Vec<bool>>>>,
    /// Time spent in row-range decodes (summed over threads).
    decode_nanos: std::sync::atomic::AtomicU64,
}

impl<S: PyramidFrameSource> PyramidFrameSource for RowSource<'_, S> {
    fn len(&self) -> usize {
        self.inner.len()
    }
    fn decode(&self, index: usize) -> Result<Frame> {
        let Some(rows) = self.rows.get(&index) else {
            return self.inner.decode(index);
        };
        let started = Instant::now();
        let decoded = self.inner.decode_rows(index, rows);
        self.decode_nanos.fetch_add(
            started.elapsed().as_nanos() as u64,
            std::sync::atomic::Ordering::Relaxed,
        );
        let (frame, valid) = decoded?;
        let mut v = self.valid.lock().unwrap_or_else(|e| e.into_inner());
        match valid {
            Some(valid) => v.insert(index, std::sync::Arc::new(valid)),
            None => v.remove(&index),
        };
        Ok(frame)
    }
    fn take_measured(&self, index: usize) -> Option<crate::align_cmd::MeasuredGroup> {
        self.inner.take_measured(index)
    }
    fn take_valid_rows(&self, index: usize) -> Option<std::sync::Arc<Vec<bool>>> {
        self.valid
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .remove(&index)
    }
}

/// One look-ahead slot: its own preparation buffers, so several frames can be
/// decoded, gathered and probed at once while the fold stays in index order.
struct FramePrep {
    warp: WarpScratch,
    planes: Vec<Vec<f32>>,
    luma: Vec<f32>,
    var: Vec<f32>,
    floor: Option<gatefloor::Probe>,
    beta: Vec<f32>,
    accepted: bool,
    /// The glint layer's weights of the frame (`glint_layer::frame_cells`),
    /// made here rather than on the fold thread.
    glint: Option<glint_layer::FrameCells>,
}

impl FramePrep {
    fn new(domain: PyramidDomain, cfg: MergeConfig) -> Self {
        let px = domain.analysis().pixels();
        Self {
            warp: WarpScratch::new(domain.full),
            planes: (0..colour_carry::band_planes())
                .map(|_| vec![0.0; px])
                .collect(),
            luma: vec![0.0; px],
            var: vec![0.0; px],
            floor: gatefloor::enabled().then(|| gatefloor::Probe::new(domain, cfg.bands)),
            beta: Vec::new(),
            accepted: false,
            glint: None,
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn prepare(
        &mut self,
        domain: PyramidDomain,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<()> {
        self.prepare_planes(
            domain, source, index, levels, noise, warps, defect, progress,
        )?;
        // The glint layer's weights of this frame, here on the preparing
        // threads, off the fold's (lane glint-ship; `None` when it is off).
        if self.accepted && glint_layer::cells_on_host() {
            self.glint = fold_trace::time(fold_trace::Step::GlintCells, || {
                glint_layer::frame_cells(index, &self.planes, &self.var)
            });
        }
        Ok(())
    }

    /// [`Self::prepare`] without the glint layer's weights.
    #[allow(clippy::too_many_arguments)]
    fn prepare_planes(
        &mut self,
        domain: PyramidDomain,
        source: &impl PyramidFrameSource,
        index: usize,
        levels: Levels,
        noise: &NoiseModel,
        warps: Option<&WarpMap>,
        defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
        progress: Option<&crate::ui_progress::Progress>,
    ) -> Result<()> {
        #[cfg(feature = "native-green-cue")]
        let mut no_cue = None;
        self.glint = None;
        self.accepted = prepare_frame_into(
            PrepBuffers {
                domain,
                warp: &mut self.warp,
                floor: self.floor.as_mut(),
                planes: &mut self.planes,
                luma: &mut self.luma,
                var: &mut self.var,
                beta: &mut self.beta,
                #[cfg(feature = "native-green-cue")]
                green_cue: &mut no_cue,
            },
            source,
            index,
            levels,
            noise,
            warps,
            defect,
            progress,
        )?;
        Ok(())
    }
}

// Fixed experiment adapter: actual load_frame/BandWorker/BandMerge::finish.
// The returned count names supplied valid cue sites, not independent evidence
// of improved detail; the independent output comparison must establish that.
#[cfg(all(test, feature = "native-green-cue"))]
pub(crate) fn green_cue_consume(
    frames: Vec<Frame>,
    noise: &NoiseModel,
    on: bool,
) -> (Vec<Vec<f32>>, usize) {
    struct Source {
        frames: Vec<Frame>,
        on: bool,
    }
    impl PyramidFrameSource for Source {
        fn len(&self) -> usize {
            self.frames.len()
        }
        fn decode(&self, index: usize) -> Result<Frame> {
            Ok(self.frames[index].clone())
        }
        fn green_cue_enabled(&self) -> bool {
            self.on
        }
    }
    assert!(!frames.is_empty());
    assert!(
        frames.iter().all(|f| !f.path.exists()),
        "generated fixture only"
    );
    let full = frames[0].geometry();
    assert_eq!(
        full,
        PlaneGeometry {
            width: 137,
            height: 95
        }
    );
    let levels = frames[0].levels;
    let domain = PyramidDomain::cropped(
        full,
        align_cmd::CropRect {
            x: 9,
            y: 6,
            width: 112,
            height: 78,
        },
    )
    .unwrap();
    let paths: Vec<_> = frames.iter().map(|f| f.path.clone()).collect();
    let entries: Vec<_> = paths
        .iter()
        .map(|p| (p.to_string_lossy(), frames[0].allocated_bytes() as u64))
        .collect();
    let map = WarpMap::new(
        strehl_core::warpmap::Provenance {
            stack: StackIdentity::from_entries("native-green-cue generated", &entries),
            strategy: "fixed identity consumer".into(),
            heldout_px: None,
            cycle_floor_px: None,
            reference: 4,
            note: "no optical alignment claim".into(),
        },
        full,
        Resampler::CatmullRom,
        vec![FrameWarp::Placed(strehl_core::align::Similarity::IDENTITY); frames.len()],
    );
    let source = Source { frames, on };
    let cfg = MergeConfig {
        bands: 3,
        ..MergeConfig::default()
    };
    assert_eq!(cfg.mean_coarse, 0);
    let mut worker = BandWorker::new(domain, cfg);
    let mut valid_supplied = 0;
    for index in 0..source.len() {
        assert!(
            worker
                .fold(&source, index, levels, noise, Some(&map), None)
                .unwrap()
        );
        if let Some(cue) = worker.green_cue.as_ref() {
            valid_supplied += cue.valid.iter().filter(|&&v| v).count();
        }
    }
    let sizes = level_sizes(112, 78, cfg.bands);
    (
        worker.merge.finish(&mut Workspace::new(&sizes)),
        valid_supplied,
    )
}

/// Decode, register and deinterleave one frame into its four CFA planes and
/// green luma. `false` means the alignment solve refused it.
///
/// **Shared by the fold and by the confidence pass, deliberately.** A
/// confidence map computed against frames registered even slightly differently
/// from the ones that were merged would be measuring the registration rather
/// than the merge, and would do it invisibly -- the map would simply read
/// "unsupported" along every edge and look like a plausible result. One copy of
/// this code is the only thing that makes the second pass comparable to the
/// first.
#[allow(clippy::too_many_arguments)]
fn load_frame(
    source: &impl PyramidFrameSource,
    index: usize,
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    scratch: &mut WarpScratch,
    floor: Option<&mut gatefloor::Probe>,
    planes: &mut [Vec<f32>],
    luma: &mut [f32],
) -> Result<bool> {
    load_frame_impl(
        source,
        index,
        domain,
        levels,
        warps,
        defect,
        scratch,
        floor,
        planes,
        luma,
        #[cfg(feature = "native-green-cue")]
        None,
    )
}

/// Frame `q`'s placement as its own gather uses it (`STREHL_REFINE_FRAMES`
/// applied), or `None` when the solve refused it: for a highlight companion
/// taken at another plane (`highlight_fusion`).
fn placement_of(map: &WarpMap, q: usize) -> Option<strehl_core::align::Similarity> {
    match map.warp(q).ok()? {
        FrameWarp::Placed(t) => Some(frame_refine::adjust(q, *t)),
        FrameWarp::Refused(_) => None,
    }
}

#[allow(clippy::too_many_arguments)]
fn load_frame_impl(
    source: &impl PyramidFrameSource,
    index: usize,
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    scratch: &mut WarpScratch,
    floor: Option<&mut gatefloor::Probe>,
    planes: &mut [Vec<f32>],
    luma: &mut [f32],
    #[cfg(feature = "native-green-cue")] cue: Option<(
        &NoiseModel,
        &mut Option<strehl_core::pyramid::native_green_cue::Cue>,
    )>,
) -> Result<bool> {
    load_frame_impl_observed(
        source,
        index,
        domain,
        levels,
        warps,
        defect,
        scratch,
        floor,
        planes,
        luma,
        #[cfg(feature = "native-green-cue")]
        cue,
        None,
    )
}

#[allow(clippy::too_many_arguments)]
fn load_frame_impl_observed(
    source: &impl PyramidFrameSource,
    index: usize,
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    scratch: &mut WarpScratch,
    floor: Option<&mut gatefloor::Probe>,
    planes: &mut [Vec<f32>],
    luma: &mut [f32],
    #[cfg(feature = "native-green-cue")] cue: Option<(
        &NoiseModel,
        &mut Option<strehl_core::pyramid::native_green_cue::Cue>,
    )>,
    progress: Option<&crate::ui_progress::Progress>,
) -> Result<bool> {
    #[cfg(feature = "native-green-cue")]
    if source.green_cue_enabled() {
        ensure!(
            defect.is_none(),
            "native green cue does not support corrected-source variance"
        );
    }
    #[cfg(feature = "native-pyramid-profile")]
    let extract_phase;
    #[cfg(feature = "native-direct-planes")]
    let direct_mode = align_cmd::direct_plane_mode()?;
    #[cfg(feature = "native-direct-planes")]
    let mut direct_consumed = false;
    #[cfg(not(feature = "native-direct-planes"))]
    let direct_consumed = false;
    {
        #[cfg(feature = "native-pyramid-profile")]
        let decode_phase = native_pyramid_profile::start(native_pyramid_profile::DECODE);
        if let Some(progress) = progress {
            progress.merge_step(index, "decode", None, "started");
        }
        let mut frame = source
            .decode(index)
            .with_context(|| format!("frame {index}"))?;
        // Lane gate-windows: member 1 as decoded, when the frame is not it.
        let member1 = member_plan::take_parked(index);
        scratch.measured = source.take_measured(index);
        scratch.assembled = scratch.measured.is_some();
        scratch.noise_scales = scratch.measured.as_ref().and_then(|m| m.noise_scales);
        scratch.fusion = None;
        // After a row-range decode, the rows that hold samples: the gather
        // refuses to read any other.
        scratch.valid_rows = source.take_valid_rows(index);
        scratch.flat = self_flat::map_for(index);
        if let Some(f) = &scratch.flat {
            self_flat::check_geometry(f, &frame)?;
        }
        ensure!(
            scratch.measured.is_none() || (warps.is_some() && defect.is_none()),
            "pixel-shift assembly needs the aligned gather and no defect correction"
        );
        // `STREHL_CARRY_RGB`: a destination with room for the carried planes
        // asks the gather for them.
        let carry = planes.len() == colour_carry::PLANES;
        scratch.carry_rgb = carry;
        scratch.carried_fresh = false;
        #[cfg(feature = "native-direct-planes")]
        ensure!(
            !(carry && direct_mode != align_cmd::DirectPlaneMode::Off),
            "{} cannot combine with direct plane gathering",
            colour_carry::ENV
        );
        validate_pyramid_frame(&frame, domain.full, index)?;
        ensure!(
            frame.levels == levels,
            "frame {index} has levels black {} white {}, but the stack was calibrated at \
             black {} white {}",
            frame.levels.black,
            frame.levels.white,
            levels.black,
            levels.white
        );
        if let Some(progress) = progress {
            progress.merge_step(index, "decode", None, "finished");
        }
        #[cfg(feature = "native-green-cue")]
        if let Some((noise, cue)) = cue {
            *cue = None;
            if source.green_cue_enabled() {
                ensure!(
                    noise.plane(CfaPlane::G1).levels == levels
                        && noise.plane(CfaPlane::G2).levels == levels,
                    "native green cue requires the injected source levels"
                );
                let ident = strehl_raw::identity_cached(&frame.path);
                ensure!(
                    strehl_core::optics::profile_for_capture_env(
                        ident.model.as_deref(),
                        ident.lens_type3
                    )?
                    .is_none(),
                    "native green cue does not support CA transport"
                );
                let pull = match warps {
                    Some(map) => match map.warp(index)? {
                        FrameWarp::Placed(t) => *t,
                        FrameWarp::Refused(_) => return Ok(false),
                    },
                    None => strehl_core::align::Similarity::IDENTITY,
                };
                let r = domain.rect;
                *cue = Some(strehl_core::pyramid::native_green_cue::prepare(
                    &frame,
                    levels,
                    noise,
                    pull,
                    [r.x, r.y, r.width, r.height],
                ));
            }
        }
        #[cfg(feature = "native-pyramid-profile")]
        drop(decode_phase);
        // ---- sensor defect correction, BEFORE THE WARP -------------------
        //
        // This ordering is the whole point of the feature and it is why these
        // four lines sit above the `warps` block rather than below it. The
        // map's coordinates name photosites. After `warp_frame_in_place` the
        // sample at (x, y) is a resampled combination of several photosites
        // from somewhere else, so the map no longer addresses anything: the
        // correction would land beside the defect and brighten clean pixels,
        // which is strictly worse than leaving it alone.
        //
        // Note that the justification is *mis-addressing*, not smearing. M101
        // measured the elected trail at 0.931 px against a 0.937 px shift
        // null, so on this body the stack does NOT spread a defect into an arc
        // -- see BUILD-DEFECT.md P2b, which refutes that premise. The ordering
        // requirement survives the refutation unchanged, because a map indexed
        // by photosite cannot address a resampled buffer however far the
        // defect did or did not travel.
        //
        // `strehl_core::defect_map`'s
        // `dust_correction_must_precede_the_warp_to_land_on_the_defect` plants
        // a mote and fails if these lines are moved below the warp;
        // `with_an_identity_warp_the_two_orderings_are_bit_identical` proves
        // that test is measuring the ordering and not the resampler.
        if let Some((plan, tally)) = defect {
            #[cfg(feature = "native-pyramid-profile")]
            let defect_phase = native_pyramid_profile::start(native_pyramid_profile::DEFECT);
            crate::stack::apply_defects(plan, &mut frame, tally, index)?;
            #[cfg(feature = "native-pyramid-profile")]
            drop(defect_phase);
        }
        #[cfg(feature = "native-boundary-radiance")]
        source.observe_boundary(index, &frame)?;
        if let Some(map) = warps {
            match map.warp(index)? {
                FrameWarp::Placed(t) => {
                    // `STREHL_REFINE_FRAMES`: the placement composed with
                    // this frame's measured residual (identity when off).
                    let t = &frame_refine::adjust(index, *t);
                    if let Some(progress) = progress {
                        progress.merge_step(index, "gather", None, "started");
                    }
                    // Lane gate-windows: the restoration's member-1 plan of
                    // a frame the fold gathers whole.
                    if member_plan::active() && scratch.columns.is_none() && scratch.bands.is_none()
                    {
                        member_plan::measure_cpu(
                            index,
                            &mut frame,
                            member1,
                            *t,
                            domain,
                            map.resampler(),
                            scratch,
                        )?;
                    }
                    // Plan X4: a base frame with a highlight companion gets
                    // its replaced sites now, from the unwarped group (or its
                    // member 1 alone, when the group was demoted).
                    if crate::highlight_fusion::companion_of(&frame.path).is_some() {
                        let r = domain.rect;
                        scratch.fusion =
                            crate::highlight_fusion::plan(crate::highlight_fusion::Inputs {
                                frame: &frame,
                                group: scratch.measured.as_ref(),
                                t: *t,
                                placement: &|q| placement_of(map, q),
                                full: domain.full,
                                rect: [r.x, r.y, r.width, r.height],
                                bands: scratch.bands.as_deref(),
                                columns: scratch.columns.as_deref(),
                                carry,
                            })?;
                    }
                    #[cfg(feature = "native-pyramid-profile")]
                    let gather_phase =
                        native_pyramid_profile::start(native_pyramid_profile::GATHER);
                    #[cfg(feature = "native-direct-planes")]
                    if direct_mode != align_cmd::DirectPlaneMode::Off
                        && align_cmd::fullres_gather_enabled()
                    {
                        align_cmd::warp_frame_fullres_into_planes::<false>(
                            &mut frame,
                            *t,
                            domain.full,
                            map.resampler(),
                            scratch,
                            domain.rect,
                            &BAND_PLANE_OFFSETS,
                            planes,
                            direct_mode,
                        )?;
                        direct_consumed = true;
                        #[cfg(test)]
                        align_cmd::direct_plane_actual_hit();
                    }
                    #[cfg(feature = "research-lens-warp")]
                    let lens_pull = source.lens_pull(index)?;
                    #[cfg(feature = "research-lens-warp")]
                    if let Some(pull) = lens_pull {
                        pull.validate_consumer(*t, domain.full, domain.rect)?;
                    }
                    #[cfg(feature = "research-lens-warp")]
                    ensure!(
                        !(direct_consumed && lens_pull.is_some()),
                        "research lens pull cannot bypass the CPU reconstructed-source consumer"
                    );
                    if !direct_consumed {
                        #[cfg(feature = "research-lens-warp")]
                        let research_consumed = if let Some(pull) = lens_pull {
                            align_cmd::warp_frame_lens_research::<false>(
                                &mut frame,
                                *t,
                                domain.full,
                                map.resampler(),
                                scratch,
                                pull,
                            )?;
                            true
                        } else {
                            false
                        };
                        #[cfg(not(feature = "research-lens-warp"))]
                        let research_consumed = false;
                        if !research_consumed {
                            align_cmd::warp_frame_in_place(
                                &mut frame,
                                *t,
                                domain.full,
                                map.resampler(),
                                scratch,
                            )?;
                        }
                    }
                    #[cfg(feature = "native-pyramid-profile")]
                    drop(gather_phase);
                    if let Some(progress) = progress {
                        progress.merge_step(index, "gather", None, "finished");
                    }
                    // This frame's own band-noise floor, at this frame's own
                    // sub-pixel phase, measured here because this is the only
                    // place the decoded frame and the transform that was
                    // actually applied to it are both in scope. See
                    // `gatefloor` for why neither a constant nor a formula can
                    // stand in for it.
                    //
                    // An unwarped frame -- `warps` is `None`, or the solve
                    // refused this one -- never reaches this line, so it keeps
                    // the shipping white-noise floor and its output is
                    // bit-identical. That is a property of the control flow,
                    // not of a tolerance.
                    if let Some(p) = floor {
                        #[cfg(feature = "native-pyramid-profile")]
                        let probe_phase =
                            native_pyramid_profile::start(native_pyramid_profile::PROBE);
                        #[cfg(feature = "research-lens-warp")]
                        if let Some(pull) = lens_pull {
                            p.measure_research(&frame, index, *t, map.resampler(), scratch, pull)?;
                        } else {
                            p.measure(&frame, index, *t, map.resampler(), scratch)?;
                        }
                        #[cfg(not(feature = "research-lens-warp"))]
                        p.measure(&frame, index, *t, map.resampler(), scratch)?;
                        #[cfg(feature = "native-pyramid-profile")]
                        drop(probe_phase);
                    }
                }
                // The solve could not connect this frame to the bracket, so its
                // geometry is unknown and folding it would put mis-registered
                // data into the merge.
                FrameWarp::Refused(_) => {
                    if let Some(progress) = progress {
                        progress.merge_step(index, "gather", None, "skipped");
                    }
                    return Ok(false);
                }
            }
        } else if let Some(progress) = progress {
            progress.merge_step(index, "gather", None, "skipped");
        }

        #[cfg(all(test, feature = "native-sensor-transfer"))]
        native_sensor_transfer::prepared(&frame, domain);
        #[cfg(feature = "native-pyramid-profile")]
        {
            extract_phase = native_pyramid_profile::start(native_pyramid_profile::EXTRACT);
        }
        if let Some(progress) = progress {
            progress.merge_step(index, "extract", None, "started");
        }
        let black = levels.black;
        if !direct_consumed {
            extract_planes_bands(
                &frame.data,
                frame.stride,
                frame.active.x,
                frame.active.y,
                black,
                domain,
                &BAND_PLANE_OFFSETS,
                &mut planes[..BAND_PLANES],
                scratch.bands.as_deref(),
                scratch.columns.as_deref(),
            )?;
        }
        if carry {
            colour_carry::copy_carried(scratch, domain, planes)?;
        }
        // Plan X4: the highlight companion blended in, as the planes are
        // lifted to f32 and before the luma is formed from them.
        if let Some(p) = scratch.fusion.as_mut() {
            p.apply_planes(planes)?;
        }
    }
    // A consumer of a few columns (`WarpScratch::columns`: the optical
    // restoration's reference tiles) reads no luma.
    if scratch.columns.is_some() {
        if let Some(progress) = progress {
            progress.merge_step(index, "extract", None, "finished");
        }
        return Ok(true);
    }

    // Green luma, `L = (G1 + G2) / 2`, exactly as `plane::green_luma`
    // computes it -- the same plane the estimator's election runs on.
    // Selecting on green only is what keeps chroma noise out of the
    // decision.
    #[cfg(feature = "native-signed-black")]
    let clamped_decisions = native_signed_black::clamped_decisions()?;
    luma.par_iter_mut()
        .zip(planes[1].par_iter().zip(planes[2].par_iter()))
        .for_each(|(luma, (g1, g2))| {
            #[cfg(not(feature = "native-signed-black"))]
            {
                *luma = 0.5 * (*g1 + *g2);
            }
            #[cfg(feature = "native-signed-black")]
            {
                // Value-only candidate retains the historical per-site clamp
                // for decisions. Reconstruction still consumes signed planes.
                *luma = if clamped_decisions {
                    0.5 * (g1.max(0.0) + g2.max(0.0))
                } else {
                    0.5 * (*g1 + *g2)
                };
            }
        });
    #[cfg(feature = "native-pyramid-profile")]
    drop(extract_phase);
    if let Some(progress) = progress {
        progress.merge_step(index, "extract", None, "finished");
    }
    Ok(true)
}

/// Check source-owned storage before any kernel can index it. Different valid
/// padding/origins are allowed; odd trailing sensels retain PlaneGeometry's
/// existing whole-quad semantics rather than imposing a new sensor restriction.
fn validate_pyramid_frame(frame: &Frame, expected: PlaneGeometry, index: usize) -> Result<()> {
    ensure!(
        expected.width > 0 && expected.height > 0 && frame.geometry() == expected,
        "frame {index} has active geometry {:?}, expected {:?}",
        frame.geometry(),
        expected
    );
    let samples = frame
        .stride
        .checked_mul(frame.buffer_height)
        .with_context(|| format!("frame {index} storage dimensions overflow"))?;
    ensure!(
        samples == frame.data.len(),
        "frame {index} storage length {} does not match stride {} x height {}",
        frame.data.len(),
        frame.stride,
        frame.buffer_height
    );
    let end_x = frame
        .active
        .x
        .checked_add(frame.active.width)
        .with_context(|| format!("frame {index} active x extent overflow"))?;
    let end_y = frame
        .active
        .y
        .checked_add(frame.active.height)
        .with_context(|| format!("frame {index} active y extent overflow"))?;
    ensure!(
        end_x <= frame.stride && end_y <= frame.buffer_height,
        "frame {index} active area exceeds decoded storage"
    );
    Ok(())
}

/// Environment control used by the registered Pyramid worker ladder.
///
/// This controls execution threads, not reduction boundaries. Conflating those
/// two jobs made the image depend on the worker count because floating-point
/// sums are not associative.
const BAND_WORKERS_ENV: &str = "STREHL_PYRAMID_WORKERS";

/// Env twin of `--confidence-map`, for a harness that cannot edit the command
/// line. The flag wins, exactly as `--n-eff-map` beats [`NEFF_ENV`].
const CONFIDENCE_ENV: &str = "STREHL_CONFIDENCE_MAP";

/// Where to write the confidence map, or `None`.
fn confidence_map_path(opts: &MergeOptions) -> Option<PathBuf> {
    if let Some(p) = &opts.confidence_map {
        return Some(p.clone());
    }
    let raw = std::env::var(CONFIDENCE_ENV).ok()?;
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        eprintln!("{CONFIDENCE_ENV} is set but empty; not writing a confidence map");
        return None;
    }
    Some(PathBuf::from(trimmed))
}

/// Folded rank centrality of the merged green-luma value among aligned
/// observations: `1 - 2 * abs(below / seen - 0.5)`.
///
/// `below` uses a strict comparison, so ties count on the at-or-above side.
/// Zero therefore includes identical observations, as well as outputs at or
/// beyond an extreme. One means equal counts below and at-or-above the output;
/// it does not establish averaging, a defect, or photographic quality. Folding
/// discards direction, and the saved map also discards the observation count.
/// This is neither calibrated confidence nor a source-contribution map.
///
/// **Why the obvious quantity is not this one, and lost.** The first design
/// here was `d_min`, the distance from the output to the *nearest* observation,
/// on the reasoning that a value nobody photographed is a value nobody can
/// vouch for. Measured against a known veiled tarsus in `bee-3-cpl` it ran
/// BACKWARDS: at matched local contrast the veiled region scored 0.848, i.e.
/// more confident than crisp neighbouring structure. The reason is that veiling
/// is averaging, and an average of frames that agree sits *close* to every one
/// of them. Distance-to-observation cannot see the failure because the failure
/// does not move the output away from the data; it moves it to the middle of
/// the data. `d_sharp` (0.909) and `spread` (0.911) failed the same way.
///
/// **Why it is not a contrast map.** It is a rank, not a magnitude: the only
/// thing each observation contributes is which side of the output it fell on,
/// so scaling the subject's contrast by any positive factor leaves every
/// comparison and therefore the whole statistic unchanged. Measured on
/// `flowers-cpl`, the corpus contrast minimum, the within-subject Spearman
/// against local contrast is 0.0566 and the decile table is flat.
///
/// **Cost.** One extra decode and warp per frame. Nothing is cached from the
/// fold because nothing can be: the frames are streamed and dropped, and the
/// merged image the observations must be compared against does not exist until
/// every one of them has already been folded.
struct Centrality {
    /// How many observations fell below the merged value at this pixel.
    below: Vec<u32>,
    /// Number of accepted frames compared at this analysis pixel. This pass
    /// does not test per-pixel warp support; it is not a coverage certificate.
    seen: Vec<u32>,
}

/// Frames per worker of the confidence pass. Its counts are integers, so any
/// split of the frames gives the same map; the split is chosen by memory
/// ([`MEMORY_BUDGET_BYTES`]) and cores, never narrower than the fold's
/// `per_chunk`. The fold's own chunking is no guide: an optically restored
/// stack folds in one chunk, which made this pass serial (81 s for the 196
/// planes of the A7CR scarab stack). A worker holds its planes, luma and
/// counts on the analysis grid, warp scratch on the full plane, and up to
/// four decoded frames (a pixel-shift group's members).
fn confidence_chunk(
    frames: usize,
    per_chunk: usize,
    domain: PyramidDomain,
    frame_bytes: usize,
) -> usize {
    let px = domain.analysis().pixels();
    let full = domain.full.pixels();
    let per_worker = 4 * (BAND_PLANES + 1) * px + 8 * px + 9 * full + 4 * frame_bytes;
    let cores = std::thread::available_parallelism().map_or(1, |n| n.get());
    let workers = (MEMORY_BUDGET_BYTES / per_worker.max(1))
        .clamp(1, cores)
        .min(frames.max(1));
    frames.div_ceil(workers).min(per_chunk.max(1)).max(1)
}

// Keep the existing confidence inputs explicit when adding the shared source.
#[allow(clippy::too_many_arguments)]
fn confidence_pass(
    source: &impl PyramidFrameSource,
    paths: &[PathBuf],
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    merged_luma: &[f32],
    per_chunk: usize,
) -> Result<Centrality> {
    confidence_pass_observed(
        source,
        paths,
        domain,
        levels,
        warps,
        defect,
        merged_luma,
        per_chunk,
        None,
    )
}

// Preserve the unobserved entry point used by independent research controls.
#[allow(clippy::too_many_arguments)]
fn confidence_pass_observed(
    source: &impl PyramidFrameSource,
    paths: &[PathBuf],
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    merged_luma: &[f32],
    per_chunk: usize,
    progress: Option<&crate::ui_progress::Progress>,
) -> Result<Centrality> {
    if let Some(progress) = progress {
        progress.confidence_started();
    }
    let geom = domain.analysis();
    let indexed: Vec<(usize, PathBuf)> = paths.iter().cloned().enumerate().collect();
    let parts: Vec<Result<Centrality>> = indexed
        .par_chunks(per_chunk.max(1))
        .map(|chunk| {
            let px = geom.pixels();
            let mut scratch = WarpScratch::new(domain.full);
            let mut planes: Vec<Vec<f32>> = (0..BAND_PLANES).map(|_| vec![0.0; px]).collect();
            let mut luma = vec![0.0f32; px];
            let mut c = Centrality {
                below: vec![0; px],
                seen: vec![0; px],
            };
            for (i, _path) in chunk {
                if !load_frame(
                    source,
                    *i,
                    domain,
                    levels,
                    warps,
                    defect,
                    &mut scratch,
                    None,
                    &mut planes,
                    &mut luma,
                )? {
                    if let Some(progress) = progress {
                        progress.confidence_frame_finished(*i, false);
                    }
                    continue;
                }
                for ((b, s), (l, m)) in c
                    .below
                    .iter_mut()
                    .zip(c.seen.iter_mut())
                    .zip(luma.iter().zip(merged_luma))
                {
                    if l < m {
                        *b += 1;
                    }
                    *s += 1;
                }
                if let Some(progress) = progress {
                    progress.confidence_frame_finished(*i, true);
                }
            }
            Ok(c)
        })
        .collect();

    let mut out: Option<Centrality> = None;
    for part in parts {
        let c = part?;
        match &mut out {
            // Addition is associative and commutative, so how the frames were
            // chunked cannot change the answer and this stays exact however
            // the workers split.
            Some(a) => {
                for i in 0..a.below.len() {
                    a.below[i] += c.below[i];
                    a.seen[i] += c.seen[i];
                }
            }
            None => out = Some(c),
        }
    }
    let out = out.context("no frames were available for the confidence pass")?;
    if let Some(progress) = progress {
        progress.confidence_finished();
    }
    Ok(out)
}

/// MEASUREMENT SCAFFOLDING, gated on `STREHL_CONFIDENCE_DEBUG=<dir>`.
///
/// `d_min` is one candidate for the per-pixel confidence quantity among
/// several, and which of them deserves to ship is an empirical question, not
/// an arguable one. Every candidate is a function of the same loaded frames,
/// so one traversal can compute all of them and they can then be scored
/// against the same controls at the cost of a single render. Nothing on the
/// default path calls this.
#[derive(Clone)]
struct Candidates {
    /// `min |L - M|` -- distance to the nearest observation.
    dmin: Vec<f32>,
    /// `min L` and `max L` -- the observation cloud's extent.
    lo: Vec<f32>,
    hi: Vec<f32>,
    /// How many observations fall below the merged value. With `seen` this
    /// gives the output's rank inside the cloud, and a rank near the middle
    /// is the signature of a merge that averaged instead of electing.
    below: Vec<u32>,
    /// How many observations sit within one sigma of the merged value.
    within: Vec<u32>,
    seen: Vec<u32>,
    /// The largest local Laplacian magnitude any frame showed here, and the
    /// luma of the frame that showed it. The distance from the output to that
    /// value asks the pointed question: *there was a sharper observation
    /// available -- did the merge deliver it?*
    best_sharp: Vec<f32>,
    l_at_sharp: Vec<f32>,
}

impl Candidates {
    fn new(px: usize) -> Self {
        Self {
            dmin: vec![f32::INFINITY; px],
            lo: vec![f32::INFINITY; px],
            hi: vec![f32::NEG_INFINITY; px],
            below: vec![0; px],
            within: vec![0; px],
            seen: vec![0; px],
            best_sharp: vec![-1.0; px],
            l_at_sharp: vec![0.0; px],
        }
    }

    /// Every reduction here is associative and commutative, so how the frames
    /// were chunked cannot change the result.
    fn absorb(&mut self, o: &Candidates) {
        for i in 0..self.dmin.len() {
            if o.dmin[i] < self.dmin[i] {
                self.dmin[i] = o.dmin[i];
            }
            if o.lo[i] < self.lo[i] {
                self.lo[i] = o.lo[i];
            }
            if o.hi[i] > self.hi[i] {
                self.hi[i] = o.hi[i];
            }
            self.below[i] += o.below[i];
            self.within[i] += o.within[i];
            self.seen[i] += o.seen[i];
            if o.best_sharp[i] > self.best_sharp[i] {
                self.best_sharp[i] = o.best_sharp[i];
                self.l_at_sharp[i] = o.l_at_sharp[i];
            }
        }
    }
}

/// Local detail energy, as the magnitude of the 4-neighbour Laplacian. The
/// border is left at zero rather than extrapolated, because a manufactured
/// edge value would be indistinguishable from a real one.
fn laplacian_abs(luma: &[f32], w: usize, h: usize, out: &mut [f32]) {
    out.fill(0.0);
    if w < 3 || h < 3 {
        return;
    }
    for y in 1..h - 1 {
        for x in 1..w - 1 {
            let i = y * w + x;
            out[i] = 4.0f32
                .mul_add(
                    luma[i],
                    -(luma[i - 1] + luma[i + 1] + luma[i - w] + luma[i + w]),
                )
                .abs();
        }
    }
}

// Same explicit inputs as the normal pass, plus the debug candidates.
#[allow(clippy::too_many_arguments)]
fn confidence_debug_pass(
    source: &impl PyramidFrameSource,
    paths: &[PathBuf],
    domain: PyramidDomain,
    levels: Levels,
    warps: Option<&WarpMap>,
    defect: Option<(&crate::stack::DefectPlan, &crate::stack::DefectTally)>,
    merged_luma: &[f32],
    sigma: &[f32],
    per_chunk: usize,
) -> Result<Candidates> {
    let geom = domain.analysis();
    let indexed: Vec<(usize, PathBuf)> = paths.iter().cloned().enumerate().collect();
    let parts: Vec<Result<Candidates>> = indexed
        .par_chunks(per_chunk.max(1))
        .map(|chunk| {
            let px = geom.pixels();
            let (gw, gh) = (geom.width, geom.height);
            let mut scratch = WarpScratch::new(domain.full);
            let mut planes: Vec<Vec<f32>> = (0..BAND_PLANES).map(|_| vec![0.0; px]).collect();
            let mut luma = vec![0.0f32; px];
            let mut sharp = vec![0.0f32; px];
            let mut c = Candidates::new(px);
            for (i, _path) in chunk {
                if !load_frame(
                    source,
                    *i,
                    domain,
                    levels,
                    warps,
                    defect,
                    &mut scratch,
                    None,
                    &mut planes,
                    &mut luma,
                )? {
                    continue;
                }
                laplacian_abs(&luma, gw, gh, &mut sharp);
                for i in 0..px {
                    let (l, m) = (luma[i], merged_luma[i]);
                    let e = (l - m).abs();
                    if e < c.dmin[i] {
                        c.dmin[i] = e;
                    }
                    if l < c.lo[i] {
                        c.lo[i] = l;
                    }
                    if l > c.hi[i] {
                        c.hi[i] = l;
                    }
                    if l < m {
                        c.below[i] += 1;
                    }
                    if e <= sigma[i] {
                        c.within[i] += 1;
                    }
                    c.seen[i] += 1;
                    if sharp[i] > c.best_sharp[i] {
                        c.best_sharp[i] = sharp[i];
                        c.l_at_sharp[i] = l;
                    }
                }
            }
            Ok(c)
        })
        .collect();

    let mut out: Option<Candidates> = None;
    for part in parts {
        let c = part?;
        match &mut out {
            Some(a) => a.absorb(&c),
            None => out = Some(c),
        }
    }
    out.context("no frames were available for the confidence debug pass")
}

/// Write every candidate as its own milli-unit map so one render decides which
/// statistic ships. Quantities that are fractions are stored in milli-units
/// too, so a single reader handles all of them.
fn write_confidence_debug(
    dir: &Path,
    c: &Candidates,
    merged_luma: &[f32],
    sigma: &[f32],
    geom: PlaneGeometry,
) -> Result<()> {
    std::fs::create_dir_all(dir)?;
    let px = geom.pixels();
    let quantise = |v: f64| -> u16 {
        let s = (v * 1000.0).round();
        if !s.is_finite() || s >= f64::from(u16::MAX) {
            u16::MAX
        } else if s <= 0.0 {
            0
        } else {
            s as u16
        }
    };
    let mut maps: Vec<(&str, Vec<u16>)> = Vec::new();
    let mut push = |name: &'static str, f: &dyn Fn(usize) -> f64| {
        maps.push((name, (0..px).map(|i| quantise(f(i))).collect()));
    };
    let s = |i: usize| f64::from(sigma[i].max(1.0));
    push("dmin", &|i| f64::from(c.dmin[i]) / s(i));
    push("dsharp", &|i| {
        f64::from((merged_luma[i] - c.l_at_sharp[i]).abs()) / s(i)
    });
    push("spread", &|i| f64::from(c.hi[i] - c.lo[i]) / s(i));
    // 1.0 when the output sits dead centre in the observation cloud, which is
    // what averaging produces; 0.0 when it sits at an extreme, which is what
    // electing a single frame produces.
    push("centrality", &|i| {
        let n = f64::from(c.seen[i].max(1));
        1.0 - 2.0 * (f64::from(c.below[i]) / n - 0.5).abs()
    });
    push("withinfrac", &|i| {
        f64::from(c.within[i]) / f64::from(c.seen[i].max(1))
    });
    for (name, q) in &maps {
        let p = dir.join(format!("{name}.tiff"));
        image_out::write_gray16(&p, geom.width as u32, geom.height as u32, q)?;
        eprintln!("confidence debug: wrote {}", p.display());
    }
    Ok(())
}

/// Write the confidence field as a single-channel 16-bit TIFF.
///
/// **Grid.** The merge's analysis plane, one value per 2x2 CFA quad. A cropped
/// analysis domain is already cropped here; do not apply its origin again.
///
/// **Values, and how they differ from `n_eff`'s.** `n_eff` is a literal frame
/// count starting at 1. This is a bounded folded rank in **milli-units**:
/// `round(1000 * (1 - 2 * abs(below / seen - 0.5)))`. Zero is one-sided,
/// including all ties; 1000 is balanced counts below versus at-or-above the
/// output. Neither endpoint establishes image quality, source ownership,
/// noise reduction, or whether the output is within the observation range.
///
/// Milli-units, not the full 16-bit range, because with `frames` observations
/// the rank can only resolve `1/frames` and a finer quantisation would invent
/// precision the data does not have; 1000 steps is already finer than any stack
/// this tool has been run on.
///
/// **Saturation is impossible by construction** -- the field is bounded above
/// by 1.0, which encodes to 1000 -- so the partition below is graded against
/// unobserved only. A pixel with zero comparisons is encoded as 65535, outside
/// the valid 0..=1000 range. This pass does not establish per-pixel warp support.
fn write_confidence_map(path: &Path, c: &Centrality, geom: PlaneGeometry) -> Result<()> {
    ensure!(
        c.below.len() == geom.pixels() && c.seen.len() == geom.pixels(),
        "confidence field is {}/{} long but the plane grid is {}x{}",
        c.below.len(),
        c.seen.len(),
        geom.width,
        geom.height
    );
    let mut q = vec![0u16; c.below.len()];
    // Every pixel lands in exactly one of these, and they sum to the total, so
    // a pixel that was never reached cannot be read as one that scored zero.
    let (mut unreached, mut graded) = (0usize, 0usize);
    let mut sum = 0.0f64;
    for ((o, &b), &s) in q.iter_mut().zip(&c.below).zip(&c.seen) {
        if s == 0 {
            *o = u16::MAX;
            unreached += 1;
            continue;
        }
        let v = 1.0 - 2.0 * (f64::from(b) / f64::from(s) - 0.5).abs();
        *o = (v * 1000.0).round() as u16;
        graded += 1;
        sum += v;
    }
    let n = q.len().max(1);
    image_out::write_gray16(path, geom.width as u32, geom.height as u32, &q)?;
    eprintln!(
        "confidence map  : wrote {} ({}x{} u16 analysis grid, rank centrality 0..1000)",
        path.display(),
        geom.width,
        geom.height
    );
    eprintln!(
        "                  graded {graded} + unreached {unreached} = {} of {n} pixels",
        graded + unreached
    );
    eprintln!(
        "                  mean {:.4} over the {graded} pixels with comparisons",
        sum / graded.max(1) as f64
    );
    eprintln!(
        "                  Observation balance: zero is one-sided (including all ties); \
         one is balanced\n                  counts below versus at-or-above the output. \
         This is not a quality grade,\n                  calibrated confidence, source ownership, \
         or a per-pixel support certificate."
    );
    eprintln!();
    Ok(())
}

/// Canonical number of arithmetic chunks in the band merge's fold.
///
/// The value was originally the number of simultaneously retained partial
/// accumulators. It remains the partitioning rule after those chunks became
/// serial and reusable, because changing it would regroup the existing sums and
/// move output bytes.
///
/// # Why execution threads are deliberately not an input
///
/// This started as `by_memory.min(available_parallelism()).min(frames)`, and
/// that was wrong for a reason worth writing down, because it was measured
/// rather than reasoned about.
///
/// The chunk count sets how the fold is partitioned, and `BandMerge::absorb`
/// sums the partial accumulators. Float addition is not associative, so a
/// different chunk count is a different reduction order and a different image.
/// Measured on flower-bud-alone-cpl, 205 frames: 2 workers against 7 differ on
/// 0.2573% of pixels, `max |delta| = 1 DN`, and *zero* pixels differ by more
/// than 1 DN. So the effect is last-bit rounding and nothing a viewer could
/// ever see -- but it is not nothing, because this repository's regression net
/// is a byte-freeze, and because the same measurement on the two backends
/// returns 99.9895% of pixels and a mean of 1820 DN, which is what a difference
/// that matters actually looks like.
///
/// `available_parallelism()` varies by machine. Leaving it in the default would
/// have meant the shipped default merge produced different bytes on a laptop
/// and a workstation, which is a bad property to hand a user and a worse one to
/// hand a byte-freeze. Every remaining input -- the budget constant, the
/// legacy per-worker size implied by the plane geometry, the frame count -- is a
/// property of the build and the stack, not of the host.
///
/// Keeping this value independent of [`BAND_WORKERS_ENV`] makes both the chunk
/// boundaries and the left-to-right absorb order canonical. Rayon still gets
/// the requested execution-thread count, and the pyramid's spatial operators
/// expose row-level work inside each accumulator, so a 16-thread run is not
/// capped at this number of chunks.
fn canonical_band_chunks(per_worker_bytes: usize, frames: usize) -> usize {
    let by_memory = (MEMORY_BUDGET_BYTES / per_worker_bytes.max(1)).max(1);
    by_memory.min(frames.max(1))
}

/// Execution threads for the fold. Unlike [`canonical_band_chunks`], this is
/// operational only and must not affect arithmetic grouping.
fn band_workers(per_worker_bytes: usize, frames: usize) -> Result<usize> {
    if let Ok(v) = std::env::var(BAND_WORKERS_ENV)
        && !v.trim().is_empty()
    {
        let n: usize = v
            .trim()
            .parse()
            .with_context(|| format!("reading {BAND_WORKERS_ENV}={v:?}"))?;
        ensure!(n >= 1, "{BAND_WORKERS_ENV} must be at least 1");
        return Ok(n.min(frames.max(1)));
    }
    // Execution threads only: the arithmetic is grouped by
    // `canonical_band_chunks`, so using every core changes no output byte
    // (bug-4 102MSDCF, 299 frames: identical pixels at 4, 16 and 32 threads).
    // It used to default to the chunk count, which left most cores idle.
    let cores = std::thread::available_parallelism().map_or(1, |n| n.get());
    Ok(cores
        .max(canonical_band_chunks(per_worker_bytes, frames))
        .min(frames.max(1)))
}

/// Execution-only override for how many frames are prepared at once.
const LOOKAHEAD_ENV: &str = "STREHL_PYRAMID_LOOKAHEAD";

/// Frames prepared concurrently ahead of the fold (decode, gather, floor
/// probe, luma, variance). Preparation reads no accumulator state and frames
/// are still folded one at a time in index order, so this changes speed and
/// memory only, never arithmetic. `1` is the serial path.
///
/// Bounded by a fixed 4 GiB allowance for the slots, and capped at 8:
/// beyond that the serial fold dominates. Feature-gated research consumers
/// that observe per-frame inputs keep the serial path.
///
/// `temporal_active` is the **runtime** decision, not the compiled feature.
/// The desktop engine compiles `temporal-energy` so its toggle can reach each
/// render, and this used to test `cfg!(feature = "temporal-energy")`, which put
/// every desktop render on the serial path even with temporal smoothing off --
/// 0.36 s against 0.28 s per frame on bug-7, 300 frames. An active temporal
/// render takes `temporal_cpu::fold` before any slot is built, so it never
/// reaches the look-ahead either way.
fn prepare_lookahead(
    workers: usize,
    domain: PyramidDomain,
    temporal_active: bool,
) -> Result<usize> {
    if temporal_active
        || cfg!(any(
            feature = "native-green-cue",
            feature = "native-direct-planes",
            feature = "native-sensor-transfer"
        ))
    {
        return Ok(1);
    }
    if let Ok(v) = std::env::var(LOOKAHEAD_ENV)
        && !v.trim().is_empty()
    {
        let n: usize = v
            .trim()
            .parse()
            .with_context(|| format!("reading {LOOKAHEAD_ENV}={v:?}"))?;
        ensure!(n >= 1, "{LOOKAHEAD_ENV} must be at least 1");
        return Ok(n);
    }
    // Calibrated, not itemised: on bug-4 102MSDCF (3516x2344 planes) each
    // extra slot raised measured peak private memory by about 1.0 GB
    // (2.8 GB serial; 5.3 / 7.3 / 9.3 GB at 3 / 5 / 7 slots), i.e. about
    // 128 bytes per full-plane site including decode and gather temporaries.
    // Slots share a 4 GiB allowance, so the default is 4 there (84 s against
    // 225 s serial, identical pixels).
    const LOOKAHEAD_BYTES: usize = 4 << 30;
    let slot = domain.full.pixels().max(domain.analysis().pixels()) * 128;
    let by_memory = (LOOKAHEAD_BYTES / slot.max(1)).max(1);
    Ok(workers.min(by_memory).clamp(1, 8))
}

/// The `lateral CA` prologue line, reporting the **resolved decision** rather
/// than the switch.
///
/// Those used to be the same thing. They stopped being so when the correction
/// was defaulted on: [`profile_for_capture_env`] returns a profile when the
/// operator is silent and the gear matches, and returns `None` for `off` --
/// which is non-empty and not `"0"`, so the previous check on the raw variable
/// printed `CORRECTING` for a render that was not correcting, and `off` for one
/// that was. **Wrong in both directions, on the one switch the default flip
/// makes load-bearing.** Found by V-CA, who also noted that the recommendation
/// to flip the default had cited this very line as evidence -- it happened to
/// be true there only because the operator had set the variable explicitly.
///
/// Resolved through exactly the call the render makes, from the same first
/// frame, so the line cannot drift from the behaviour it describes without the
/// render drifting too. `optics.rs` calls a silent disagreement between switch
/// and behaviour "the exact failure mode this whole milestone is trying to
/// escape"; this line was an instance of it.
///
/// Shared by both merge prologues on purpose. The estimator -- the default path
/// -- printed no CA line at all, so on the backend most renders actually use, a
/// correction that is now always on was reported nowhere. Two copies of this
/// logic would be free to disagree; one cannot.
fn ca_status_line(first_frame: &Path) -> String {
    let ident = strehl_raw::identity(first_frame);
    let set = std::env::var(strehl_core::optics::CA_ENV).ok();
    let asked = set.as_deref().filter(|k| !k.trim().is_empty());
    match strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3) {
        Ok(Some(p)) => match asked {
            Some(k) => format!("CORRECTING, profile {:?} (operator asked for {k:?})", p.key),
            None => format!("CORRECTING, profile {:?} (gear matched; default on)", p.key),
        },
        Ok(None) => match asked {
            Some(k) => format!("off (operator asked for {k:?})"),
            None => format!(
                "off (no profile for body {:?} / lens {:?})",
                ident.model.as_deref().unwrap_or("UNKNOWN"),
                ident.lens_type3
            ),
        },
        // Unreachable in practice -- an unparseable key fails argument handling
        // long before a render starts -- but stated as `off` because that is
        // what the render would do, and this line's whole purpose is to not
        // guess.
        Err(e) => format!("off (unusable setting: {e})"),
    }
}

/// Prepared input/configuration state. RAW preparation remains in run_pyramid;
/// all pixel arithmetic below this boundary is shared with decoded-CFA tests.
struct PreparedPyramid<'a> {
    paths: &'a [PathBuf],
    geom: PlaneGeometry,
    levels: Levels,
    noise: NoiseModel,
    wb: Option<[f32; 3]>,
    xyz_to_cam: Option<([[f32; 3]; 3], String)>,
    frame_bytes: usize,
    alignment: Option<(WarpMap, &'static str, align_cmd::CoverFit)>,
    domain: PyramidDomain,
    sizes: Vec<strehl_core::pyramid::LevelSize>,
    defect_plan: Option<crate::stack::DefectPlan>,
    prologue_secs: f64,
    align_secs: f64,
    t_start: Instant,
    exposure: Exposure,
}

/// `strehl stack --merge pyramid`: the Laplacian multi-band merge, on the
/// shipped path.
///
/// This is the merge every good render in this project's corpus came from. It
/// was reachable only from `crates/strehl-cli/examples/blend-render.rs` -- an
/// example, which ships nothing -- and this function is that example's fold
/// wired to the real command, the real registration and the real develop path.
///
/// # What it does that the estimator does not
///
/// Selection is per band and per coefficient rather than per pixel. A depth
/// boundary therefore becomes a transition inside each band's own frequency
/// range instead of a step in the image, and the exponent ramps with scale, so
/// the fine bands run near winner-take-all (all the acuity, and a wrong pick
/// there is one invisible high-frequency coefficient) while the coarse bands
/// stay gently blended (a wrong pick there IS the "cut-out sticker" rim).
///
/// # What it does NOT do, stated because it is a real difference
///
/// * **No photometric normalisation.** `--photometric` is the estimator's, and
///   `main.rs` refuses the pair rather than accepting a flag it would ignore.
/// * **No clip census, no outlier rejection, no halo correction, and no
///   through-focus statistics.** Those are stages of the estimator path and
///   none of them is what this arm is.
/// * **No gate ladder.** Its gate is a band-power threshold, not the
///   estimator's focus-noise gate, and the two are not the same number.
fn run_pyramid(opts: &MergeOptions) -> Result<()> {
    // A mistyped value stops here, not after the alignment.
    crate::hot_sites::mode()?;
    // Plan X4: highlight companions decoded once for the preview and the
    // render.
    let _highlights = crate::highlight_fusion::Run::begin();
    // Measured once, before the lateral-CA preview, so the preview measures
    // the channels the render will actually use.
    let _axial = axial_colour::install_if_requested(opts)?;
    // An earlier render's refinement, reused: no preview pass, and the
    // render gathers exactly as that render did (a region-only repair).
    let reused = ca_refine::reused()?;
    ensure!(
        opts.region_only.is_none()
            || reused.is_some()
            || !(ca_refine::requested()? && ca_refine::applicable(opts)?),
        "region-only repair reuses the original render's lateral-CA refinement: pass \
         --reuse-ca-from with its render log (or --refine-ca off)"
    );
    if let Some(reused) = reused {
        ca_refine::install_reused(&reused);
        let out = run_pyramid_final(opts);
        strehl_core::optics::set_ca_refinement(None);
        return out;
    }
    let refined = ca_refine::requested()? && ca_refine::applicable(opts)?;
    // Lane gate-windows: under windows-first the restoration plans from
    // member 1 of every group, which the gate cannot move
    // (`member_plan`).
    let _member_plan = member_plan::enable_if_requested(opts)?;
    if refined {
        ca_refine::run_refined(opts)?;
    } else {
        run_pyramid_final(opts)?;
    }
    // After the photograph is written, never before: it reads, and changes
    // nothing the render made.
    focus_evidence::run_pending(opts)
}

/// Whether the fold keeps alternate frames in separate half-stack
/// accumulators: for the optical restoration's noise measurement, and for
/// the calibrated fusion's gains (not in a lateral-CA preview).
fn halves_wanted() -> bool {
    optical_restore::active() || (fusion_calibrated::requested() && !ca_refine::preview_active())
}

/// The render that writes the output: one pyramid render, or the two folds
/// of `STREHL_FUSION=calibrated`.
fn run_pyramid_final(opts: &MergeOptions) -> Result<()> {
    if fusion_calibrated::requested() {
        fusion_calibrated::run(opts)
    } else {
        run_pyramid_once(opts)
    }
}

/// One pyramid render. [`run_pyramid`] calls it once, or twice -- a preview
/// and the refined render -- under `STREHL_REFINE_CA=on`.
///
/// A defaulted optical restoration that measured depth during the fold and
/// found none renders again without restoring: the bytes an unrestored
/// render would have had from the start (its fold has no half-stacks and its
/// own canonical chunks). One extra fold on a stack with no usable depth.
fn run_pyramid_once(opts: &MergeOptions) -> Result<()> {
    // X1: a pass interrupted by a lost graphics device runs again as
    // `STREHL_GPU_LOST` says (`gpu_lost::surviving`).
    let attempt = || gpu_lost::surviving(|| run_pyramid_attempt(opts));
    match attempt() {
        Err(e) if e.downcast_ref::<depth_guide::Unmeasured>().is_some() => {
            eprintln!(
                "optical restore : the depth measured during the fold is unusable; rendering \
                 again without the restoration"
            );
            let _without = optical_restore::Without::new(format!("{e:#}"));
            attempt()
        }
        other => other,
    }
}

fn run_pyramid_attempt(opts: &MergeOptions) -> Result<()> {
    // Ask once, up front, and throw the answer away. `warp_frame_in_place`
    // re-reads the profile per frame, so a typo'd STREHL_FIX_CA would otherwise
    // surface only after a full decode.
    align_cmd::preflight_ca_profile()?;
    let cfg = opts.pyramid;
    ensure!(cfg.bands >= 1, "--pyramid-bands must be at least 1");
    ensure!(
        cfg.gate.is_finite() && cfg.gate >= 0.0,
        "--pyramid-gate must be finite and non-negative"
    );
    ensure!(
        cfg.exponent.is_finite() && cfg.exponent > 0.0,
        "--pyramid-exponent must be finite and positive"
    );
    ensure!(
        cfg.sharpen_per_octave.is_finite() && cfg.sharpen_per_octave >= 1.0,
        "--pyramid-sharpen must be finite and at least 1.0 (1.0 disables the ramp)"
    );
    // Same rule and same reason as the estimator arm: a viewing control asked
    // for without --srgb is an error, refused before a frame is read, because a
    // user who believes they brightened the measurement file and did not has no
    // way to find out.
    let exposure = Exposure::resolve(opts.srgb, opts.exposure, opts.auto_exposure)?;

    let t_start = Instant::now();
    // Plan X4: this render's highlight account (empty without companions).
    let _highlights = crate::highlight_fusion::Render::begin();
    // `STREHL_PIXEL_SHIFT=remosaic`: one frame per focal plane (member 1 of
    // each recorded four-shot group), its measured channels assembled at the
    // gather. Off (the default) stacks every RAW as an ordinary frame.
    let stack_groups = if ca_refine::preview_active() {
        crate::pixel_shift_cmd::StackGroups::for_ca_preview(&opts.dir, opts.limit)?
    } else {
        crate::pixel_shift_cmd::StackGroups::from_env(&opts.dir, opts.limit)?
    };
    let paths = match &stack_groups {
        Some(g) => g.planes.clone(),
        None => crate::raw_paths(&opts.dir, opts.limit)?,
    };
    let paths = only_frame(paths);
    if let Some(g) = &stack_groups {
        eprintln!("{}", g.banner());
    }
    if let Some(line) = crate::demoted_noise::banner()? {
        eprintln!("{line}");
    }
    if let Some(first) = paths.first()
        && let Some(line) = colour_components::banner(first)?
    {
        eprintln!("{line}");
    }
    #[cfg(feature = "research-lens-warp")]
    let lens_map = crate::lens_research::load_for_render(&paths)?;
    crate::sony_focus_cmd::print_preflight(&paths);
    ensure!(
        paths.len() < u16::MAX as usize,
        "{} frames exceeds the u16 frame-index range",
        paths.len()
    );

    let mut sensor_provenance = if opts.sensor_master.enabled() {
        Some(sensor_master::Provenance::capture(opts, &paths)?)
    } else {
        None
    };
    let progress = crate::ui_progress::Progress::new(paths.len());
    progress.stage("read");
    let t_prologue = Instant::now();
    let first = strehl_raw::decode(&paths[0]).context("decoding the first frame")?;
    #[cfg(feature = "research-lens-warp")]
    if let Some(lens) = &lens_map {
        lens.validate_frame(0, &first)?;
    }
    let prologue_secs = t_prologue.elapsed().as_secs_f64();
    let geom = first.geometry();
    let levels = first.levels;
    let camera = first.camera.clone();
    let iso = first.iso;
    let wb = first.wb_gains();
    let xyz_to_cam = first.xyz_to_cam_rgb_with_source();
    let frame_bytes = first.allocated_bytes();
    if let Some(provenance) = sensor_provenance.as_mut() {
        provenance.bind_first(&first);
    }
    let active = first.active;
    drop(first);

    let noise = calibrated_noise(profile::noise_model_for(&camera, iso, levels), &paths);
    // `STREHL_FILLED_SITES=noise` (P6): the body's filled-sites map; off, the
    // model is untouched.
    let noise = crate::filled_sites::attach(noise, &camera, active)?;
    // `STREHL_SITE_HITS=reject` (P2): the test reads this model; off, nothing.
    crate::site_hits::install(&noise)?;
    if stack_groups.is_none() && crate::site_hits::active()? {
        eprintln!(
            "site hits       : not tested -- not a four-shot stack (the test's witnesses are a \
             group's other members)"
        );
    }
    // `STREHL_SELF_FLAT`: the response maps, built from every raw frame of
    // the stack before the fold (cached for a second pass over the stack).
    let _self_flat =
        self_flat::install_if_requested(&paths, stack_groups.as_ref(), &noise, &camera)?;
    // Coverage must be resolved before any pyramid-sized allocation or banner
    // is produced: under Crop, the rectangle is the level-zero geometry rather
    // than a writer-time view onto `geom`.
    progress.stage("alignment");
    let t_align = Instant::now();
    #[cfg(feature = "research-lens-warp")]
    let alignment = if let Some(lens) = &lens_map {
        Some((lens.map().clone(), "research-lens-envelope", lens.fit()))
    } else {
        alignment_for_observed(&opts.dir, &paths, opts.resampler, progress.observer())?.map(
            |(m, how)| {
                let (m, fit) = align_cmd::cover_or_explain(m, opts.cover);
                (m, how, fit)
            },
        )
    };
    #[cfg(not(feature = "research-lens-warp"))]
    let alignment = alignment_for_observed(&opts.dir, &paths, opts.resampler, progress.observer())?
        .map(|(m, how)| {
            let (m, fit) = align_cmd::cover_or_explain(m, opts.cover);
            (m, how, fit)
        });
    let align_secs = t_align.elapsed().as_secs_f64();
    // `STREHL_HOT_SITES`: the stack's hot sensor sites, taken out of every
    // later decode of its frames while this pass runs. After the alignment
    // and not in the lateral-colour preview: neither depends on the switch.
    let hot_sites = if ca_refine::preview_active() {
        None
    } else {
        crate::hot_sites::install_if_requested(
            stack_groups.as_ref(),
            &paths,
            alignment.as_ref().map(|(map, _, _)| map),
            &noise,
        )?
    };
    let domain = pyramid_domain(geom, opts.cover, alignment.as_ref().map(|(_, _, fit)| fit))?;
    #[cfg(feature = "native-direct-planes")]
    align_cmd::local_placement::preflight(&paths, geom, alignment.as_ref().map(|(map, _, _)| map))?;
    let analysis_geom = domain.analysis();
    let sizes = level_sizes(analysis_geom.width, analysis_geom.height, cfg.bands);

    eprintln!("{}", merge_banner(MergeBackend::Pyramid));
    eprintln!("camera          : {camera}");
    eprintln!("lateral CA      : {}", ca_status_line(&paths[0]));
    eprintln!(
        "iso             : {}",
        iso.map(|v| format!("{v:.0}")).unwrap_or("UNKNOWN".into())
    );
    eprintln!(
        "levels          : black {}, white {}",
        levels.black, levels.white
    );
    eprintln!("{}", provenance_line(&noise));

    // ---- sensor defect correction ----------------------------------------
    //
    // Built once here and borrowed by the fold and by both confidence passes,
    // so all three see the identical frames. **Off by default** --
    // `defect_request_from_env` returns `Off` when `STREHL_DEFECT` is unset --
    // because two lanes hunting the same mote disagree by 17x and the
    // contradiction is unadjudicated; see `stack::defect_request_from_env`,
    // which carries that argument in full. When it IS switched on,
    // `defect_preflight` still requires the frames themselves to show the
    // darkening before any site is corrected, which is the staleness argument
    // this answers. This comment read "**On by default**, and safe to be on by
    // default", contradicting the function it cites.
    let defect_request = crate::stack::defect_request_from_env()?;
    let defect_plan = crate::stack::defect_preflight(&defect_request, &noise, &paths)?;
    // The focus pass reads the render's own frames, placements, grids and
    // noise model, after the photograph is written (not for a preview).
    let focus_inputs = (focus_evidence::mode()? != focus_evidence::Mode::Off
        && !ca_refine::preview_active())
    .then(|| focus_evidence::Inputs {
        paths: paths.clone(),
        map: alignment.as_ref().map(|(map, _, _)| map.clone()),
        domain,
        sizes: sizes.clone(),
        noise: noise.clone(),
    });
    let source = RawPyramidSource {
        paths: &paths,
        #[cfg(feature = "research-lens-warp")]
        lens: lens_map.as_ref(),
        groups: stack_groups.as_ref(),
        layout: std::sync::OnceLock::new(),
        serial: std::sync::atomic::AtomicBool::new(false),
    };
    let rendered = run_pyramid_prepared_with_sensor(
        opts,
        PreparedPyramid {
            paths: &paths,
            geom,
            levels,
            noise,
            wb,
            xyz_to_cam,
            frame_bytes,
            alignment,
            domain,
            sizes,
            defect_plan,
            prologue_secs,
            align_secs,
            t_start,
            exposure,
        },
        &source,
        sensor_provenance,
    );
    if let Some(line) = stack_groups.as_ref().and_then(|g| g.journal_line()) {
        eprintln!("{line}");
    }
    if stack_groups.is_some()
        && let Some(line) = crate::site_hits::report_line()
    {
        eprintln!("{line}");
    }
    if let Some(line) = stack_groups.as_ref().and_then(|g| g.stillness_line()) {
        eprintln!("{line}");
    }
    // Lane frame-blur: the capture checker's "moved while shooting" verdict,
    // as its record keeps it (read, never recomputed; nothing when the
    // capture was checked without the switch or before it existed).
    if stack_groups.is_some()
        && !ca_refine::preview_active()
        && let Some(words) =
            crate::follow_smear::recorded_words(&crate::align_cmd::cache_root(), &opts.dir)
    {
        eprintln!("moved           : {words}");
    }
    // Lane qf-lightwarn: the light's steps between planes, as the capture
    // checker recorded them (read, never measured here): the warning, or
    // what the checker read when nothing warns; nothing when it read
    // nothing.
    if !ca_refine::preview_active()
        && let Some(line) = crate::light_check::recorded(&crate::align_cmd::cache_root(), &opts.dir)
            .and_then(|(r, total)| crate::light_check::line(&r, total))
    {
        eprintln!("light           : {line}");
    }
    // Frontier P4 step 1: what was done with each four-shot group, said and
    // kept beside the render's output (not for the lateral-colour preview).
    if let Some(g) = stack_groups.as_ref() {
        if let Some(line) = g.groups_line() {
            eprintln!("{line}");
        }
        if !ca_refine::preview_active()
            && let Some(out) = opts.out.as_ref().or(opts.linear_master.as_ref())
        {
            match g.write_records(&opts.dir, out) {
                Ok(path) => eprintln!("four-shot record: {}", path.display()),
                Err(e) => eprintln!("four-shot record: not written ({e:#})"),
            }
        }
    }
    if let Some(hot) = &hot_sites {
        eprintln!("{}", hot.summary());
        if let Some(out) = opts.out.as_ref().or(opts.linear_master.as_ref()) {
            match hot.write(out) {
                Ok(path) => eprintln!("hot-site map    : {}", path.display()),
                Err(e) => eprintln!("hot-site map    : not written ({e:#})"),
            }
        }
    }
    if let Some(line) = crate::highlight_fusion::summary() {
        eprintln!("{line}");
    }
    crate::highlight_fusion::report_use();
    if rendered.is_ok()
        && let Some(inputs) = focus_inputs
    {
        focus_evidence::remember(inputs);
    }
    rendered
}

#[cfg(test)]
fn run_pyramid_prepared(
    opts: &MergeOptions,
    prepared: PreparedPyramid<'_>,
    source: &impl PyramidFrameSource,
) -> Result<()> {
    ensure!(
        !opts.sensor_master.enabled(),
        "synthetic prepared sources cannot claim native sensor provenance"
    );
    run_pyramid_prepared_with_sensor(opts, prepared, source, None)
}

/// Whether the lateral-colour preview pass is running ([`ca_refine`]): lane
/// qf-pinned's `STREHL_HIGHLIGHT_PINNED_HUE` blends as off there.
pub(crate) fn ca_preview_active() -> bool {
    ca_refine::preview_active()
}

/// Per-capture lateral-CA refinement (`--refine-ca` / `STREHL_REFINE_CA`,
/// default ON).
///
/// A preview merge of a subset of frames, rendered with the active profile,
/// is measured for the red and blue displacement it still shows
/// (`strehl_core::ca_refine`); the measured residual is installed on top of
/// the profile (`strehl_core::optics::set_ca_refinement`) and the stack is
/// rendered again in full. MEASURED in
/// `experiments/image-quality-2026-11-02/results.md` section 3c.
mod ca_refine {
    use super::*;
    use std::sync::Mutex;
    use strehl_core::ca_refine::Residual;
    use strehl_core::optics::{CaRefinement, ChannelRefinement};

    pub(super) const ENV: &str = "STREHL_REFINE_CA";
    /// The render log of an earlier render whose refinement is reused.
    pub(super) const REUSE_ENV: &str = "STREHL_REUSE_CA_FROM";
    /// A refinement beyond these bounds is refused, not applied: the
    /// residuals measured across the corpus were at most ~250 ppm and 0.35 px.
    const MAX_SCALE: f64 = 1000e-6;
    const MAX_TRANSLATION: f64 = 1.5;

    static STRIDE: AtomicUsize = AtomicUsize::new(0);
    /// Frames the preview has taken so far, and how many it will take.
    static TAKEN: AtomicUsize = AtomicUsize::new(0);
    static TAKING: AtomicUsize = AtomicUsize::new(0);
    static RESULT: Mutex<Option<Option<Residual>>> = Mutex::new(None);

    pub(super) fn requested() -> Result<bool> {
        match std::env::var(ENV) {
            Err(std::env::VarError::NotPresent) => Ok(true),
            Err(e) => Err(e).context(ENV),
            Ok(v) => match v.trim() {
                "" | "0" | "off" => Ok(false),
                "on" | "1" => Ok(true),
                other => anyhow::bail!("{ENV}={other:?} is not on or off"),
            },
        }
    }

    /// Whether a refinement can do anything for this render. The preview
    /// measures the full-resolution mosaic, so binned output is out; the CA
    /// correction runs inside warp application, so alignment must be on; and
    /// the refinement adds to an active profile, so the capture's gear must
    /// match one (and `--fix-ca` / `STREHL_FIX_CA` must not have turned it
    /// off). Otherwise the render proceeds exactly as without the switch.
    pub(super) fn applicable(opts: &MergeOptions) -> Result<bool> {
        if !opts.demosaic || !align_cmd::align_enabled() {
            return Ok(false);
        }
        let paths = only_frame(crate::raw_paths(&opts.dir, opts.limit)?);
        let Some(first) = paths.first() else {
            return Ok(false);
        };
        let ident = strehl_raw::identity(first);
        Ok(
            strehl_core::optics::profile_for_capture_env(ident.model.as_deref(), ident.lens_type3)?
                .is_some(),
        )
    }

    pub(super) fn preview_active() -> bool {
        STRIDE.load(Ordering::Relaxed) > 0
    }

    /// [`preview_keeps`] without its progress side effect, for planning which
    /// frames the fold will decode.
    pub(super) fn preview_would_keep(index: usize) -> bool {
        let stride = STRIDE.load(Ordering::Relaxed);
        stride <= 1 || on_stride(index, stride)
    }

    /// Every `stride`-th frame counted from the first frame
    /// `STREHL_FRAME_PARITY` keeps (index 0 when it is unset or `even`, so
    /// the default preview is unchanged). Counting from 0 under `odd`, an
    /// even stride kept no frame at all and the preview failed ("every frame
    /// was refused by the alignment solve"; found 2026-11-16 on the A7CR
    /// four-shot run, whose 784 raw files give stride 8).
    fn on_stride(index: usize, stride: usize) -> bool {
        let first = match std::env::var("STREHL_FRAME_PARITY").ok().as_deref() {
            Some("odd") => 1,
            Some(other) => other
                .split_once('-')
                .and_then(|(a, _)| a.parse::<usize>().ok())
                .unwrap_or(0),
            None => 0,
        };
        index >= first && (index - first).is_multiple_of(stride)
    }

    pub(super) fn preview_keeps(index: usize) -> bool {
        let stride = STRIDE.load(Ordering::Relaxed);
        let keep = stride <= 1 || on_stride(index, stride);
        if keep && stride > 0 {
            let taken = TAKEN.fetch_add(1, Ordering::Relaxed) + 1;
            crate::ui_progress::fringe_preview("folded", taken, TAKING.load(Ordering::Relaxed));
        }
        keep
    }

    /// `STREHL_CA_PREVIEW_DUMP=<path>` (a diagnostic, lane gate-windows):
    /// the preview's measured mosaic is written to `<path>` (f32,
    /// little-endian, row-major) and its size beside it (the path with the
    /// extension `json`). Unset (the default), nothing is written.
    pub(super) const PREVIEW_DUMP_ENV: &str = "STREHL_CA_PREVIEW_DUMP";

    pub(super) fn capture(width: usize, height: usize, mosaic: &[f32]) {
        if let Some(path) = std::env::var_os(PREVIEW_DUMP_ENV).filter(|p| !p.is_empty()) {
            let path = std::path::PathBuf::from(path);
            let bytes: Vec<u8> = mosaic.iter().flat_map(|v| v.to_le_bytes()).collect();
            let size = format!("{{\"width\": {width}, \"height\": {height}}}\n");
            if let Err(e) = std::fs::write(&path, bytes)
                .and_then(|()| std::fs::write(path.with_extension("json"), size))
            {
                eprintln!("CA refinement   : {PREVIEW_DUMP_ENV}: {e}");
            }
        }
        let r = strehl_core::ca_refine::measure_mosaic(width, height, mosaic);
        *RESULT.lock().unwrap_or_else(|e| e.into_inner()) = Some(r);
    }

    /// How the preview is measured (lane gate-windows, round 3). Today
    /// (`mosaic`): each colour from its own sites of the fused mosaic
    /// ([`capture`]). Under `STREHL_PIXEL_SHIFT_OFFSETS=windows-first` the
    /// master is made of assembled planes, whose red is measured at every
    /// site; the preview then measures the full-resolution colour the master
    /// is built from (`rgb`: the native planes and the carried channels,
    /// interleaved as the master's are), with the measurement's full band
    /// (`ca_refine::measure`), or limited to the band where lateral colour
    /// shows as a fringe (`band`: `ca_refine::measure_band`, 1 and 8 px).
    /// `STREHL_CA_PREVIEW_MEASURE=mosaic|rgb|band` (an experiment knob)
    /// chooses; unset, windows-first (the default, on a four-shot render:
    /// `windows_first_in_force`) takes `band` and every other render
    /// `mosaic`.
    pub(super) const PREVIEW_MEASURE_ENV: &str = "STREHL_CA_PREVIEW_MEASURE";

    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    pub(super) enum PreviewMeasure {
        Mosaic,
        Rgb,
        Band,
    }

    pub(super) fn preview_measure() -> Result<PreviewMeasure> {
        let windows_first = crate::pixel_shift_cmd::windows_first_in_force()?;
        match std::env::var(PREVIEW_MEASURE_ENV)
            .ok()
            .as_deref()
            .map(str::trim)
        {
            None | Some("") if windows_first => Ok(PreviewMeasure::Band),
            None | Some("") | Some("mosaic") => Ok(PreviewMeasure::Mosaic),
            Some("rgb") => Ok(PreviewMeasure::Rgb),
            Some("band") => Ok(PreviewMeasure::Band),
            Some(other) => {
                anyhow::bail!("{PREVIEW_MEASURE_ENV}={other:?} is not mosaic, rgb or band")
            }
        }
    }

    /// The preview measured on full-resolution interleaved RGB (`width x
    /// height x 3`, [`PreviewMeasure::Rgb`] or [`PreviewMeasure::Band`]).
    /// Under [`PREVIEW_DUMP_ENV`] the RGB is written beside the dump path
    /// (extension `rgb`).
    pub(super) fn capture_rgb(width: usize, height: usize, rgb: &[f32], how: PreviewMeasure) {
        if let Some(path) = std::env::var_os(PREVIEW_DUMP_ENV).filter(|p| !p.is_empty()) {
            let path = std::path::PathBuf::from(path);
            let bytes: Vec<u8> = rgb.iter().flat_map(|v| v.to_le_bytes()).collect();
            let size = format!("{{\"width\": {width}, \"height\": {height}, \"channels\": 3}}\n");
            if let Err(e) = std::fs::write(path.with_extension("rgb"), bytes)
                .and_then(|()| std::fs::write(path.with_extension("json"), size))
            {
                eprintln!("CA refinement   : {PREVIEW_DUMP_ENV}: {e}");
            }
        }
        let r = match how {
            PreviewMeasure::Band => {
                strehl_core::ca_refine::measure_band(width, height, rgb, BAND_FINE, BAND_COARSE)
            }
            _ => strehl_core::ca_refine::measure(width, height, rgb),
        };
        eprintln!(
            "CA refinement   : the preview measured on its full-resolution colour ({how:?}, {PREVIEW_MEASURE_ENV})"
        );
        *RESULT.lock().unwrap_or_else(|e| e.into_inner()) = Some(r);
    }

    /// [`PreviewMeasure::Band`]'s difference of Gaussians, px: about 0.02 to
    /// 0.2 cycles a pixel, the band in which the review of lane gate-windows
    /// measured the masters' lateral colour.
    const BAND_FINE: f64 = 1.0;
    const BAND_COARSE: f64 = 8.0;

    /// Every `stride`-th frame for the preview: at least ~32 frames, at most
    /// every 8th (every 8th measured within 2 ppm of the full stack on bug-4
    /// and 42 ppm low on bee-3, at a sixth of the time).
    fn stride_for(frames: usize) -> usize {
        (frames / 32).clamp(1, 8)
    }

    fn line(name: &str, c: &strehl_core::ca_refine::ChannelFit) -> String {
        format!(
            "{name} t ({:+.3}, {:+.3}) px, scale {:+.1} ppm ({} of {} tiles, rms {:.3} px)",
            c.translation.0,
            c.translation.1,
            c.scale * 1e6,
            c.kept,
            c.measured,
            c.rms
        )
    }

    pub(super) fn run_refined(opts: &MergeOptions) -> Result<()> {
        let raws = only_frame(crate::raw_paths(&opts.dir, opts.limit)?);
        // The stride stays derived from the RAW file count, as before
        // pixel-shift stacks folded one frame per group: deriving it from the
        // focal planes would fold different preview planes and move the
        // measured refinement.
        let frames = raws.len();
        // The list both passes align and fold: one frame per focal plane under
        // `STREHL_PIXEL_SHIFT`, else every RAW (`run_pyramid_once`). Aligning
        // every RAW of a pixel-shift stack cost 110 s on the A7CR scarab run
        // and wrote a map nothing read.
        let paths = match crate::pixel_shift_cmd::StackGroups::from_env(&opts.dir, opts.limit)? {
            Some(g) => only_frame(g.planes),
            None => raws.clone(),
        };
        // Align first, with progress, so a fresh stack's alignment is visible
        // in the desktop; both passes below then load it from the cache.
        let aligned = {
            let progress = crate::ui_progress::Progress::new(paths.len());
            progress.stage("alignment");
            alignment_for_observed(&opts.dir, &paths, opts.resampler, progress.observer())?
        };
        // Lane gate-windows, rule 51: under windows-first the refinement an
        // earlier render of this capture measured, under the same binary,
        // arguments, environment, files and alignment, is kept; with it the
        // preview pass is not run again.
        let key = super::member_plan::refinement_key(&raws, aligned.as_ref().map(|(m, _)| m));
        drop(aligned);
        if let Some(r) = key.as_deref().and_then(super::member_plan::kept_refinement) {
            eprintln!(
                "CA refinement   : KEPT from an earlier windows-first render of this capture; no \
                 preview pass"
            );
            if let Some(r) = &r {
                eprintln!("{}", exact_line(r));
            }
            strehl_core::optics::set_ca_refinement(r);
            let out = run_pyramid_final(opts);
            strehl_core::optics::set_ca_refinement(None);
            return out;
        }
        begin_preview_of(frames, paths.len());
        // Lateral colour by component: the preview gathers red's and blue's
        // own bands alone, so what it measures is the own bands' residual,
        // which is what the refinement then corrects.
        colour_components::set_own_only(colour_components::mode()? != colour_components::Mode::Off);
        let preview = run_pyramid_once(opts);
        colour_components::set_own_only(false);
        let measured = end_preview();
        preview.context("lateral-CA refinement preview pass")?;
        install(measured);
        if let Some(k) = &key {
            super::member_plan::keep_refinement(k, strehl_core::optics::ca_refinement());
        }
        let out = run_pyramid_final(opts);
        strehl_core::optics::set_ca_refinement(None);
        out
    }

    /// Start a preview over every Nth of `frames` (see [`stride_for`]):
    /// clear any refinement, skip frames, silence desktop progress.
    #[cfg(feature = "multi-stack")]
    pub(super) fn begin_preview(frames: usize) {
        begin_preview_of(frames, frames);
    }

    /// [`begin_preview`] with the stride derived from `frames` and the
    /// progress total from the `folded` frames the passes actually walk (the
    /// focal planes of a pixel-shift stack).
    fn begin_preview_of(frames: usize, folded: usize) {
        let stride = stride_for(frames);
        strehl_core::optics::set_ca_refinement(None);
        *RESULT.lock().unwrap_or_else(|e| e.into_inner()) = None;
        eprintln!(
            "CA refinement   : PREVIEW pass over every {stride}th of {frames} frames, measuring the \
             lateral CA the profile leaves (default; --refine-ca=off skips it)"
        );
        TAKEN.store(0, Ordering::Relaxed);
        TAKING.store(folded.div_ceil(stride), Ordering::Relaxed);
        crate::ui_progress::fringe_preview("started", 0, folded.div_ceil(stride));
        STRIDE.store(stride, Ordering::Relaxed);
        crate::ui_progress::set_muted(true);
    }

    /// End the preview and take what its writer measured.
    /// The refinement to the last bit, for `--reuse-ca-from`: red then blue,
    /// each scale, x and y translation.
    pub(super) fn exact_line(r: &CaRefinement) -> String {
        format!(
            "                  exact red {:?} {:?} {:?} blue {:?} {:?} {:?} (scale, tx, ty)",
            r.red.scale,
            r.red.translation.0,
            r.red.translation.1,
            r.blue.scale,
            r.blue.translation.0,
            r.blue.translation.1
        )
    }

    /// What an earlier render did about lateral CA, read from its log.
    #[derive(Debug, Clone, Copy, PartialEq)]
    pub(super) struct Reused {
        pub refinement: Option<CaRefinement>,
        /// The log carried the refinement to the last bit (`exact_line`),
        /// not only the rounded `measured` lines of older renders.
        pub exact: bool,
    }

    pub(super) fn reused() -> Result<Option<Reused>> {
        let Some(path) = std::env::var_os(REUSE_ENV).filter(|v| !v.is_empty()) else {
            return Ok(None);
        };
        let file = std::fs::File::open(&path)
            .with_context(|| format!("opening {}", Path::new(&path).display()))?;
        parse_reused(std::io::BufReader::new(file))
            .with_context(|| {
                format!(
                    "reading the CA refinement of {}",
                    Path::new(&path).display()
                )
            })
            .map(Some)
    }

    /// The first refinement decision in a render log. A log without one
    /// measured nothing (no profile, refinement off), which is reused as none.
    pub(super) fn parse_reused(mut log: impl std::io::BufRead) -> Result<Reused> {
        let parse_fit = |line: &str| -> Option<ChannelRefinement> {
            let t = line.split_once("t (")?.1;
            let (pair, rest) = t.split_once(')')?;
            let (x, y) = pair.split_once(',')?;
            let ppm = rest.split_once("scale ")?.1.split_once(" ppm")?.0;
            Some(ChannelRefinement {
                scale: ppm.trim().parse::<f64>().ok()? * 1e-6,
                translation: (x.trim().parse().ok()?, y.trim().parse().ok()?),
            })
        };
        let (mut red, mut blue) = (None, None);
        let mut decided: Option<Reused> = None;
        let mut raw = Vec::new();
        loop {
            raw.clear();
            if log.read_until(b'\n', &mut raw)? == 0 {
                break;
            }
            let line = String::from_utf8_lossy(&raw);
            if let Some(found) = decided {
                // The exact line follows the decision, if the render wrote it.
                if let Some(values) = line.split_once(" exact red ") {
                    let v: Vec<f64> = values
                        .1
                        .split_whitespace()
                        .filter(|t| *t != "blue")
                        .take(6)
                        .map(str::parse)
                        .collect::<Result<_, _>>()
                        .context("the exact CA refinement line does not parse")?;
                    anyhow::ensure!(v.len() == 6, "the exact CA refinement line is short");
                    return Ok(Reused {
                        refinement: Some(CaRefinement {
                            red: ChannelRefinement {
                                scale: v[0],
                                translation: (v[1], v[2]),
                            },
                            blue: ChannelRefinement {
                                scale: v[3],
                                translation: (v[4], v[5]),
                            },
                        }),
                        exact: true,
                    });
                }
                return Ok(found);
            }
            if !line.contains("CA refinement") && !line.starts_with("                  ") {
                continue;
            }
            if line.contains("measured red t (") {
                red = parse_fit(&line);
            } else if line.contains("measured blue t (") {
                blue = parse_fit(&line);
            } else if line.contains("NOT APPLIED") {
                return Ok(Reused {
                    refinement: None,
                    exact: true,
                });
            } else if line.contains("APPLIED on top of the profile") {
                let (Some(red), Some(blue)) = (red, blue) else {
                    anyhow::bail!("the log applied a CA refinement it did not state");
                };
                decided = Some(Reused {
                    refinement: Some(CaRefinement { red, blue }),
                    exact: false,
                });
            }
        }
        Ok(decided.unwrap_or(Reused {
            refinement: None,
            exact: true,
        }))
    }

    pub(super) fn install_reused(reused: &Reused) {
        match &reused.refinement {
            None => eprintln!(
                "CA refinement   : REUSED -- the earlier render applied none; no preview pass"
            ),
            Some(r) => {
                eprintln!(
                    "CA refinement   : REUSED from the earlier render ({}); no preview pass",
                    if reused.exact {
                        "exact"
                    } else {
                        "rounded as its log printed it"
                    }
                );
                eprintln!("{}", exact_line(r));
            }
        }
        strehl_core::optics::set_ca_refinement(reused.refinement);
    }

    pub(super) fn end_preview() -> Option<Residual> {
        crate::ui_progress::set_muted(false);
        STRIDE.store(0, Ordering::Relaxed);
        let total = TAKING.load(Ordering::Relaxed);
        crate::ui_progress::fringe_preview("finished", total, total);
        RESULT
            .lock()
            .unwrap_or_else(|e| e.into_inner())
            .take()
            .flatten()
    }

    /// Report a measured residual and install it as the refinement when it is
    /// inside the bounds; otherwise leave the profile alone.
    pub(super) fn install(measured: Option<Residual>) {
        let refinement = match measured {
            None => {
                eprintln!(
                    "CA refinement   : NOT APPLIED -- the preview gave no fit (too little \
                     structure, or an output mode the preview cannot measure); rendering with \
                     the profile alone"
                );
                None
            }
            Some(r) => {
                let ok = |c: &strehl_core::ca_refine::ChannelFit| {
                    c.scale.abs() <= MAX_SCALE
                        && c.translation.0.abs() <= MAX_TRANSLATION
                        && c.translation.1.abs() <= MAX_TRANSLATION
                };
                eprintln!("CA refinement   : measured {}", line("red", &r.red));
                eprintln!("                  measured {}", line("blue", &r.blue));
                if ok(&r.red) && ok(&r.blue) {
                    let c = |f: &strehl_core::ca_refine::ChannelFit| ChannelRefinement {
                        scale: f.scale,
                        translation: f.translation,
                    };
                    eprintln!(
                        "                  APPLIED on top of the profile for the render below"
                    );
                    let refinement = CaRefinement {
                        red: c(&r.red),
                        blue: c(&r.blue),
                    };
                    eprintln!("{}", exact_line(&refinement));
                    Some(refinement)
                } else {
                    eprintln!(
                        "                  NOT APPLIED -- beyond the bounds ({:.0} ppm, {MAX_TRANSLATION} px)",
                        MAX_SCALE * 1e6
                    );
                    None
                }
            }
        };
        strehl_core::optics::set_ca_refinement(refinement);
    }
}

/// `STREHL_HALVES_DUMP=<dir>` (diagnostic, off by default): write the two
/// finished half-stacks (every second folded frame, and the others) as they
/// leave the merge, before restoration and colour: `even-<p>.f32` and
/// `odd-<p>.f32` per plane, little-endian `f32`, row-major, with `halves.json`
/// giving the width, height and plane count. Their difference is the merge's
/// own noise at half the frames, their mean its signal; an instrument for the
/// gate (survey 2026-12-05 E1 to E3), not a product output. Costs nothing
/// unset.
fn dump_halves(size: LevelSize, even: &[Vec<f32>], odd: &[Vec<f32>]) -> Result<()> {
    let Ok(dir) = std::env::var("STREHL_HALVES_DUMP") else {
        return Ok(());
    };
    let dir = std::path::PathBuf::from(dir);
    std::fs::create_dir_all(&dir)?;
    for (name, planes) in [("even", even), ("odd", odd)] {
        for (p, plane) in planes.iter().enumerate() {
            let bytes: Vec<u8> = plane.iter().flat_map(|v| v.to_le_bytes()).collect();
            std::fs::write(dir.join(format!("{name}-{p}.f32")), bytes)?;
        }
    }
    std::fs::write(
        dir.join("halves.json"),
        format!(
            "{{\"width\":{},\"height\":{},\"planes\":{}}}
",
            size.width,
            size.height,
            even.len()
        ),
    )?;
    eprintln!(
        "halves dump     : {} planes of {}x{} each to {}",
        even.len(),
        size.width,
        size.height,
        dir.display()
    );
    Ok(())
}

/// The merge configuration a temporal render uses: the temporal guide is
/// defined for the mean base band only (`temporal_cpu::preflight`).
#[cfg(feature = "temporal-energy")]
fn temporal_compatible(cfg: MergeConfig) -> MergeConfig {
    MergeConfig {
        base: BaseBand::Mean,
        ..cfg
    }
}

#[cfg(all(test, feature = "temporal-energy"))]
#[test]
fn a_default_temporal_render_passes_the_temporal_preflight() {
    // The desktop compiles temporal-energy; with "Temporal detail smoothing"
    // on, every render refused to start once the default base band became
    // weighted. The adjusted default must pass, and the unadjusted one is
    // still refused, so this test cannot pass vacuously.
    let default = MergeConfig::default();
    assert!(temporal_cpu::preflight(default, 4, None, false).is_err());
    temporal_cpu::preflight(temporal_compatible(default), 4, None, false)
        .expect("the default merge, adjusted, must be temporal-compatible");
}

/// The environment twin of `--refine-ca`.
pub const REFINE_CA_ENV: &str = ca_refine::ENV;
pub const REUSE_CA_ENV: &str = ca_refine::REUSE_ENV;

fn run_pyramid_prepared_with_sensor(
    opts: &MergeOptions,
    prepared: PreparedPyramid<'_>,
    source: &impl PyramidFrameSource,
    sensor_provenance: Option<sensor_master::Provenance>,
) -> Result<()> {
    #[cfg(feature = "native-pyramid-profile")]
    native_pyramid_profile::begin(true)?;
    let PreparedPyramid {
        paths,
        geom,
        levels,
        noise,
        wb,
        xyz_to_cam,
        frame_bytes,
        alignment,
        domain,
        sizes,
        defect_plan,
        prologue_secs,
        align_secs,
        t_start,
        exposure,
    } = prepared;
    ensure!(!paths.is_empty(), "Pyramid source has no frames");
    ensure!(
        source.len() == paths.len(),
        "Pyramid source count differs from prepared inputs"
    );
    #[cfg(feature = "direct-cfa-gather")]
    if align_cmd::direct_cfa::enabled()? {
        align_cmd::direct_cfa::validate_domain(paths, alignment.as_ref().map(|(map, _, _)| map), domain.rect)?;
    }
    coarse_evidence::preflight(opts, sizes.len() - 1)?;
    one_exposure::preflight(opts)?;
    let mut cfg = coarse_evidence::for_pass(opts.pyramid, ca_refine::preview_active());
    cfg = one_exposure::for_pass(cfg, &noise, ca_refine::preview_active());
    #[cfg(feature = "temporal-energy")]
    let temporal_mode = temporal_cpu::environment_mode()?;
    // A lateral-CA preview skips frames, and the temporal guide pairs each
    // frame with its neighbours; the preview only measures channel alignment.
    #[cfg(feature = "temporal-energy")]
    let temporal_active = temporal_mode != strehl_core::pyramid::temporal_energy::Mode::Off
        && !ca_refine::preview_active();
    #[cfg(not(feature = "temporal-energy"))]
    let temporal_active = false;
    // The temporal guide is defined for the mean base band only; the default
    // became the weighted base (image-quality-2026-11-02 section 1b), which
    // made every temporal render refuse to start.
    #[cfg(feature = "temporal-energy")]
    if temporal_active && cfg.base != BaseBand::Mean {
        eprintln!(
            "base band       : MEAN for this render -- temporal detail smoothing is defined for the mean base band only"
        );
        cfg = temporal_compatible(cfg);
    }
    #[cfg(feature = "temporal-energy")]
    if temporal_active {
        temporal_cpu::preflight(
            cfg,
            paths.len(),
            alignment.as_ref().map(|(map, _, _)| map),
            opts.region_recipe.is_some(),
        )?;
        ensure!(
            !opts.sensor_master.enabled(),
            "experimental temporal energy does not support sensor-master output"
        );
        if let Some(output) = opts.out.as_deref() {
            temporal_cpu::receipt_preflight(output)?;
        }
        eprintln!(
            "temporal energy : EXPERIMENTAL {:?}; finest two E/complete-F guides, fixed [1,2,1]/4.\n                  Ordered dense-bracket falsifier; weak single-frame detail can be lost. Default remains Off.",
            temporal_mode
        );
    }
    ensure!(
        !(axial_colour::is_active() && temporal_active),
        "{}=on cannot combine with temporal energy",
        axial_colour::ENV
    );
    let _carry = colour_carry::activate_if_requested(opts, temporal_active)?;
    let _restore = optical_restore::activate_if_requested(opts, temporal_active)?;
    if pits::follows() {
        pits::preflight(opts, colour_carry::band_planes(), sizes.len() - 1)?;
    }
    optical_restore::set_capture(&opts.dir, paths.first().map(|p| p.as_path()));
    depth_guide::set_focus_step(&opts.dir)?;
    optical_restore::set_noise(&noise);
    // Lane qf-pinned: a misspelt value fails here, also on a capture
    // without highlight groups (where no frame would read it).
    crate::highlight_fusion::pinned_hue()?;
    // Plan S4/X6: the capture's subject (or `--subject`) places the write's
    // white on its diffuse level; none, and the tone is the frame rule's.
    let _tone_subject = image_out::tone_subject::activate(&opts.dir)?;
    ensure!(
        !(temporal_active && (colour_carry::active() || optical_restore::active())),
        "{} and {} cannot combine with temporal energy",
        colour_carry::ENV,
        optical_restore::ENV
    );
    let progress = crate::ui_progress::Progress::new(paths.len());
    let analysis_geom = domain.analysis();
    let repairs = region_repair::Repairs::load(opts.region_recipe.as_deref())?;
    repairs.preflight(
        paths.len(),
        domain,
        alignment.as_ref().map(|(map, _, _)| map),
        alignment.as_ref().map(|(_, _, fit)| *fit),
    )?;
    let defect_tally = crate::stack::DefectTally::default();
    let defect = defect_plan.as_ref().map(|p| (p, &defect_tally));
    if let Some(p) = &defect_plan {
        eprintln!("{}", p.describe());
    }
    if let Some(note) = crate::pixel_shift_cmd::unassembled_four_shot_note(&opts.dir) {
        eprintln!("{note}");
    }
    eprintln!(
        "frames          : {} from {}  (first decode {prologue_secs:.2} s)",
        paths.len(),
        opts.dir.display()
    );
    eprintln!(
        "planes          : {} x {} per CFA plane",
        geom.width, geom.height
    );
    if domain.is_cropped() {
        eprintln!(
            "analysis domain : {} x {} at full-plane origin ({}, {}) -- Crop is applied \
             BEFORE luma, variance, weighting and accumulation",
            analysis_geom.width, analysis_geom.height, domain.rect.x, domain.rect.y
        );
    }
    eprintln!("--- the merge ---");
    eprintln!(
        "bands           : {} Laplacian levels + 1 base, coarsest {} x {}",
        sizes.len() - 1,
        sizes[sizes.len() - 1].width,
        sizes[sizes.len() - 1].height
    );
    eprintln!(
        "selection       : {}",
        match cfg.select {
            SelectMode::SoftPower =>
                "SOFT -- weight = (band power above the noise floor)^exponent, a convex \
                 combination.\n                  Sign coherence is free: a convex combination \
                 cannot take adjacent\n                  coefficients from opposite-signed \
                 frames, which is the ringing a\n                  coefficient-wise argmax \
                 produces.",
            SelectMode::HardMax =>
                "HARD -- argmax of band power. THE CONTROL ARM, the textbook PMax rule.",
        }
    );
    eprintln!(
        "noise gate      : {:.2} x the modelled band-noise power. Below it, NO frame may win \
         and the\n                  merge averages -- which is the correct estimator when there \
         is no\n                  information, and the only operation that gets below \
         single-frame noise.",
        cfg.gate
    );
    eprintln!(
        "ensemble gate   : {}",
        if cfg.ensemble && cfg.select == SelectMode::SoftPower {
            "ON -- a coefficient selects only where the stack as a whole shows signal \
             (one\n                  frame dominating the rest, or detail adding coherently \
             across\n                  frames); elsewhere it is the plain mean of every frame.\n\
             \x20                 STREHL_PYRAMID_ENSEMBLE=0 turns it off."
        } else {
            "off"
        }
    );
    eprintln!(
        "pooled evidence : {}",
        if cfg.pooled_evidence {
            "ON -- each band selects on its own and every finer band's energy, so coarse \
             bands\n                  follow the frames that are in focus there instead of \
             a defocused frame's\n                  spread light. STREHL_PYRAMID_POOLED_EVIDENCE=0 \
             turns it off."
        } else {
            "off"
        }
    );
    if cfg.pooled_evidence {
        eprintln!(
            "pooled ratio    : {:.2} -- each finer level counts this many times its next \
             coarser one (STREHL_PYRAMID_POOLED_RATIO).",
            cfg.pooled_evidence_ratio
        );
    }
    if let Some(line) = coarse_evidence::banner(opts.pyramid, cfg) {
        eprintln!("{line}");
    }
    eprintln!("exponent        : {:.2}", cfg.exponent);
    eprintln!(
        "per-band exp    : {}   (coarsest -> finest)",
        (0..sizes.len() - 1)
            .rev()
            .map(|k| format!("{:.0}", cfg.exponent_at(k, sizes.len() - 1)))
            .collect::<Vec<_>>()
            .join(" ")
    );
    eprintln!(
        "                  sharpness ramps {:.1}x per octave toward the fine bands. A wrong \
         pick in a\n                  fine band is one high-frequency coefficient nobody can \
         see; a wrong pick\n                  in a coarse band IS the rim.",
        cfg.sharpen_per_octave
    );
    eprintln!(
        "base band       : {}",
        match cfg.base {
            BaseBand::Mean => "plain mean across frames",
            BaseBand::WeightedFromCoarsest =>
                "weighted by the coarsest band's weight, reduced once onto the base grid",
        }
    );
    eprintln!(
        "not applied     : photometric gain, clip census, outlier rejection, halo correction, \
         through-focus\n                  statistics. Those are the --merge estimator path's \
         stages; this arm is the merge only."
    );

    // ---- registration -----------------------------------------------------
    //
    // The same resolver the estimator uses, so STREHL_WARPMAP, STREHL_ALIGN and
    // --resampler behave identically on both arms and a sidecar solved for one
    // is the sidecar the other gathers through.
    cover_mode_line(opts);
    match &alignment {
        Some((map, how, fit)) => {
            let p = map.provenance();
            eprintln!(
                "alignment       : ON ({how}), reference frame {}, {} placed / {} refused, \
                 {:.1} s",
                p.reference,
                map.placed_count(),
                map.refused_count(),
                align_secs
            );
            eprintln!(
                "  held-out err  : {}   resampler: {:?}",
                p.heldout_px
                    .map(|e| format!("{e:.3} px"))
                    .unwrap_or("NOT MEASURED".into()),
                map.resampler()
            );
            match fit {
                // Same wording, from the same function, as the estimator arm.
                // The two backends resolving one mode from one field and
                // printing it through one function is deliberate: the failure
                // this file has actually shipped is a fix that reached one
                // backend and not the other.
                align_cmd::CoverFit::Cropped { k, rect } => {
                    eprintln!("{}", align_cmd::crop_banner(*k, *rect, map.geometry()))
                }
                align_cmd::CoverFit::Scaled(k) if *k >= 0.999_999 => {
                    eprintln!("  coverage      : every frame covers the whole grid; no crop needed")
                }
                align_cmd::CoverFit::Scaled(k) => eprintln!(
                    "  coverage      : field of view scaled to {k:.4} so that EVERY frame covers \
                     every pixel ({:.1}% of width dropped, then upsampled to keep the output \
                     dimensions).",
                    100.0 * (1.0 - k)
                ),
                align_cmd::CoverFit::Uncovered => eprintln!(
                    "  coverage      : WARNING -- could not fit a fully covered grid; the render \
                     may contain black regions where no frame reaches."
                ),
            }
        }
        None => eprintln!(
            "alignment       : OFF -- frames are combined unregistered. M86 measured 232.7 px of \
             drift on bee-3-cpl."
        ),
    }

    // ---- the fold ---------------------------------------------------------
    // Budget against the original full plane even under Crop. A worker still
    // owns a full decoded frame and full-plane warp scratch, and retaining the
    // pre-M130 budget keeps the canonical accumulator count (hence
    // floating-point reduction order) stable. The actual BandMerge and frame
    // workspaces below use the smaller analysis domain.
    let budget_sizes = level_sizes(geom.width, geom.height, cfg.bands);
    let acc_floats =
        BandMerge::planning_accumulator_floats(geom.width, geom.height, BAND_PLANES, cfg);
    let ws_floats = FrameWorkspace::planning_floats(&budget_sizes, BAND_PLANES);
    // Preserve the pre-M172 partition formula exactly. It now chooses
    // arithmetic chunks, not simultaneously resident workers. Four planes
    // even under `STREHL_CARRY_RGB`, so the carried render's native planes
    // are folded in the same chunks, hence bit-identical, to a plain one's.
    let planning_bytes =
        4 * (acc_floats + ws_floats + (BAND_PLANES + 2) * geom.pixels()) + frame_bytes;
    // `STREHL_OPTICAL_RESTORE` folds in one chunk: two half-stack
    // accumulators are already resident, and a second chunk would hold a
    // retained and a scratch copy of each.
    let canonical_chunks = if halves_wanted() {
        1
    } else {
        canonical_band_chunks(planning_bytes, paths.len())
    };
    // The rule's slots count for the threads and in the plan's line. Not for
    // the chunks: a chunk's bounds are arithmetic, and the levels the rule
    // leaves alone would get other bytes.
    let slot_bytes = 4 * BandMerge::planning_relative_floats(
        domain.analysis().width,
        domain.analysis().height,
        colour_carry::band_planes(),
        cfg,
    );
    let workers = band_workers(planning_bytes + slot_bytes, paths.len())?;
    let per_chunk = paths.len().div_ceil(canonical_chunks);
    let lookahead = prepare_lookahead(workers, domain, temporal_active)?.min(per_chunk.max(1));
    #[cfg(feature = "temporal-energy")]
    if temporal_active {
        // Explicit extra-buffer preflight; never change canonical arithmetic chunks.
        let reserved = planning_bytes
            .checked_add(temporal_cpu::extra_buffer_bytes(
                &budget_sizes,
                frame_bytes,
                workers,
            )?)
            .context("temporal worker buffer reservation overflow")?;
        let guide_bytes = temporal_cpu::memory_preflight(reserved, 4 * acc_floats, &sizes)?;
        eprintln!(
            "temporal memory : at most {guide_bytes} guide-field bytes, one bounded ring; regathered centers, unchanged canonical partition"
        );
    }
    eprintln!(
        "memory plan     : {canonical_chunks} canonical chunks, 1 reusable frame worker, \
         1 retained + 1 scratch accumulator, {workers} execution threads\n                  \
         CONSTANT in the frame count and reduction order. Chunks run serially; spatial work \
         uses\n                  the execution pool. {BAND_WORKERS_ENV}=N changes threads, never \
         arithmetic.\n                  {lookahead} frame(s) prepared ahead in parallel and folded in \
         index order ({LOOKAHEAD_ENV}=1 is serial).",
    );
    let accumulators = if halves_wanted() {
        2
    } else {
        canonical_chunks.min(2)
    };
    if let Some(line) = coarse_evidence::memory_line(slot_bytes, accumulators) {
        eprintln!("{line}");
    }

    let warps = alignment.as_ref().map(|(m, _, _)| m);
    // STREHL_REFINE_FRAMES: one gather of every frame to measure what the
    // alignment leaves between neighbouring planes, before anything else
    // gathers them.
    let _frames = frame_refine::install_if_requested(source, paths.len(), domain, levels, warps)?;
    // A render run again after its depth proved unusable during the fold:
    // abandon the defaulted restoration here, where and as the pre-pass's
    // failure would have (the chunks above were planned with it on).
    if let Some(why) = optical_restore::abandoned_before()
        && optical_restore::defaulted()
        && optical_restore::active()
    {
        optical_restore::abandon_depth(&format!("its depth measurement failed: {why}"));
    }
    // Lane gate-windows: the member-1 plan kept from an earlier render of
    // this capture, if any (rule 51).
    member_plan::prepare_store(paths, domain, warps, &|i| source.files_of(i));
    // The optical restoration's depth map, measured during the fold where
    // nothing else needs it first (`STREHL_DEPTH_PASS`).
    let tap = match depth_guide::begin_tap(
        paths.len(),
        domain,
        warps,
        defect_plan.is_some(),
        temporal_active,
    ) {
        Ok(t) => t,
        Err(e) if optical_restore::defaulted() && !depth_guide::requested()? => {
            optical_restore::abandon_depth(&format!("its depth measurement failed: {e:#}"));
            None
        }
        Err(e) => return Err(e),
    };
    // STREHL_FUSION=depth: one gather of every frame to measure the focus
    // plane, before the fold. The guide replaces the election, so the
    // ensemble gate (a judgement on the election) is off for this render.
    let depth_result = if tap.is_some() {
        Ok(None)
    } else {
        depth_guide::install_if_requested(
            source,
            paths.len(),
            domain,
            levels,
            warps,
            cfg.bands,
            &noise,
        )
    };
    let _depth = match depth_result {
        Ok(d) => d,
        // A defaulted restoration whose depth measurement cannot run (no
        // focus peaks, too few placed frames) leaves the render unrestored.
        Err(e) if optical_restore::defaulted() && !depth_guide::requested()? => {
            optical_restore::abandon_depth(&format!("its depth measurement failed: {e:#}"));
            None
        }
        Err(e) => return Err(e),
    };
    if let Some(guide) = depth_guide::active() {
        ensure!(
            cfg.select == strehl_core::pyramid::SelectMode::SoftPower,
            "{}=depth replaces the soft election; --pyramid-select hard-max cannot combine with it",
            depth_guide::ENV
        );
        ensure!(
            !temporal_active,
            "{}=depth cannot combine with temporal energy",
            depth_guide::ENV
        );
        // The surface prior keeps the election, and with it the ensemble gate.
        if !guide.is_prior() {
            cfg.ensemble = false;
        }
    }
    #[cfg(feature = "native-boundary-radiance")]
    let observed_source =
        native_boundary_radiance::ObservedSource::new(source, levels, &noise, domain, warps)?;
    #[cfg(feature = "native-boundary-radiance")]
    let source = &observed_source;
    let t_fold = Instant::now();
    // The ensemble gate's dominance null depends only on the number of frames
    // folded and costs ~2.7 s at 1,444 frames on one thread, so it is computed
    // on a spare thread from now, beside the fold, instead of inside the
    // collapse, which reads the same cached value. The count is the planned
    // frames the alignment placed; if the fold ends with another count, the
    // collapse computes that one as before.
    let expected_frames = fold_decode_plan(paths.len())
        .into_iter()
        .filter(|&i| warps.is_none_or(|m| matches!(m.warp(i), Ok(FrameWarp::Placed(_)))))
        .count();
    std::thread::spawn(move || strehl_core::pyramid::prepare_ensemble_null(&cfg, expected_frames));
    let pool = std::sync::Arc::new(
        ThreadPoolBuilder::new()
            .num_threads(workers)
            .build()
            .context("building Pyramid execution pool")?,
    );
    // E4: only the repair pass, against the original render's master. No
    // ordinary fold, so no frame outside the regions' ranges is decoded.
    if let Some(plan) = &opts.region_only {
        let refused = region_only::refusals(opts, temporal_active, _frames.is_some());
        ensure!(
            refused.is_empty(),
            "region-only repair is not possible here: {}",
            refused.join("; ")
        );
        return region_only::render(region_only::Inputs {
            opts,
            plan,
            repairs: &repairs,
            cx: region_repair::RepairContext {
                source,
                domain,
                config: cfg,
                levels,
                noise: &noise,
                warps,
                defect,
                per_chunk,
                progress: progress.observer(),
            },
            pool: &pool,
            wb,
            xyz_to_cam: xyz_to_cam.as_ref(),
            exposure,
            progress: &progress,
        });
    }
    // `--keep-window`: the bench's one place of this stack, kept as it is folded.
    let _filling = window::begin(&window::Pass {
        paths,
        files_of: &|i| source.files_of(i),
        warps,
        fit: alignment.as_ref().map(|(_, _, fit)| fit),
        domain,
        levels,
        noise: &noise,
        cfg,
        per_chunk,
        halves: halves_wanted(),
        refusal: if temporal_active {
            Some("temporal energy puts its own evidence in the fold")
        } else if repairs.active() {
            Some("source-region repair folds parts of the picture anew")
        } else if depth_guide::requested()? || fusion_calibrated::requested() {
            Some("depth-guided fusion (STREHL_FUSION) makes its own selection")
        } else {
            None
        },
    })?;
    let (mut worker, gpu_line) = BandWorker::for_route(
        domain,
        cfg,
        temporal_active,
        gpu_prep_refusal(warps, defect_plan.is_some(), levels)?,
    )?;
    eprintln!("gpu fold        : {gpu_line}");
    if pits::follows() {
        let sites = domain.analysis().pixels();
        worker.seen = Some(pits::Seen::new(sites, &noise, worker.gpu_active()));
        #[cfg(feature = "gpu")]
        if let Some(gpu) = worker.gpu.as_mut() {
            gpu.number_planes(paths.len());
        }
    }
    {
        use strehl_core::pyramid as p;
        let lift = match worker.merge.planes() {
            p::SITE_LIFT_PLANES => Some(("site lift      ", p::SITE_LIFT_ENV)),
            p::GREEN_PAIR_PLANES => Some(("green pair lift", p::GREEN_PAIR_ENV)),
            _ => None,
        };
        if let Some((what, env)) = lift {
            let on = worker.merge.site_lift();
            eprintln!("{what} : {} ({env})", ["off", "on"][usize::from(on)]);
            if worker.merge.site_detail_whole() {
                eprintln!("site differences: whole ({})", p::SITE_DETAIL_ENV);
            }
        }
    }
    // The desktop's per-plane maps (implementation plan 6.8): the evidence
    // file beside the output and, under a GPU fold, the device's maps of
    // each frame's weights. Observers only: nothing here reaches the fold.
    progress.begin_evidence(worker.merge.sizes(), opts.out.as_deref());
    #[cfg(feature = "gpu")]
    enable_gpu_support(&mut worker, &progress);
    // The lateral-colour preview measures depth too, when the render after
    // it will restore: to predict the reference crops that render captures
    // as it folds (plan stage Q18). Device energies only.
    let preview_tap = if worker.gpu_prep
        && ca_refine::preview_active()
        && optical_restore::capture_enabled()?
        && optical_restore::would_activate(opts, temporal_active)
        && !std::env::var(DEPTH_DEVICE_ENV).is_ok_and(|v| v.trim() == "off")
    {
        depth_guide::begin_preview_tap(paths.len(), domain)
    } else {
        None
    };
    // The depth measurement taken during a GPU-prepared fold: its band
    // energies on the device (plan stage Q6a), unless switched off.
    #[cfg(feature = "gpu")]
    if worker.gpu_prep
        && depth_guide::tap_active()
        && !std::env::var(DEPTH_DEVICE_ENV).is_ok_and(|v| v.trim() == "off")
        && let Some(gpu) = worker.gpu.as_mut()
    {
        let [s1, s2] = depth_guide::record_sigmas();
        let (t1, t2) = (
            axial_colour::gaussian_taps(s1),
            axial_colour::gaussian_taps(s2),
        );
        let check = std::env::var(DEPTH_CHECK_ENV).is_ok_and(|v| v.trim() == "1");
        match gpu.enable_depth(
            [(t1.0, &t1.1), (t2.0, &t2.1)],
            depth_guide::RECORD_CELL,
            check,
        ) {
            Ok(()) => {
                worker.luma_tap.device = true;
                worker.luma_tap.check = check;
                eprintln!(
                    "depth energies  : on the device ({DEPTH_DEVICE_ENV}=off measures them on \
                     the CPU){}",
                    if check {
                        format!("; each frame checked against the CPU's ({DEPTH_CHECK_ENV})")
                    } else {
                        String::new()
                    }
                );
            }
            Err(why) => eprintln!("depth energies  : on the CPU ({why})"),
        }
    }
    // GS3: the glint layer, accumulated beside the fold (`glint_layer`): on
    // the host when the host prepares frames, else on the device from its
    // depth energies.
    let _glint_layer = {
        let g = domain.analysis();
        let guard = glint_layer::begin(
            g.width,
            g.height,
            colour_carry::band_planes(),
            temporal_active,
        )?;
        match (guard, worker.gpu_prep) {
            (Some(guard), true) => {
                #[cfg(feature = "gpu")]
                let device = match (worker.luma_tap.device, worker.gpu.as_mut()) {
                    (true, Some(gpu)) => gpu.enable_glint(
                        glint_layer::power().unwrap_or(glint_layer::POWER),
                        glint_layer::SCALE,
                        glint_layer::W_MAX,
                        glint_layer::weight_mode().unwrap_or(glint_layer::WEIGHT_EXCESS),
                        glint_layer::noise_factor(),
                        glint_layer::lines(),
                    ),
                    (false, _) => Err("the depth energies are measured on the CPU".to_string()),
                    (true, None) => Err("no device".to_string()),
                };
                #[cfg(not(feature = "gpu"))]
                let device: std::result::Result<(), String> = Err("built without the GPU".into());
                match device {
                    Ok(()) => {
                        glint_layer::on_device();
                        eprintln!("glint layer     : accumulated on the device");
                        Some(guard)
                    }
                    Err(why) => {
                        eprintln!("glint layer     : off -- {why}");
                        None
                    }
                }
            }
            (guard, _) => guard,
        }
    };
    // Preparing on the device folds frame by frame; decoding still runs ahead.
    let lookahead = if worker.gpu_prep { 1 } else { lookahead };
    // Under GPU preparation the fold's own CPU work is staging and the depth
    // records: a pool of a few threads, so its idle workers do not spin
    // against the decoders (MEASURED on the A7CR scarab run: 32 threads
    // spent 270 core-seconds more for a slower fold). Threads only, never
    // arithmetic. The full pool stays for the work after the fold.
    let small_pool = if worker.gpu_prep {
        let threads = std::env::var(FOLD_POOL_ENV)
            .ok()
            .and_then(|v| v.trim().parse::<usize>().ok())
            .filter(|n| (1..=256).contains(n))
            .unwrap_or(GPU_PREP_FOLD_THREADS);
        Some(
            ThreadPoolBuilder::new()
                .num_threads(workers.min(threads))
                .build()
                .context("building the GPU fold's pool")?,
        )
    } else {
        None
    };
    let fold_pool = small_pool.as_ref().unwrap_or(&*pool);
    // A GPU chunk's accumulators live on the device until the chunk ends, so
    // the desktop's live mid-chunk accumulator view has nothing to read.
    let live_view = !worker.gpu_active();
    // Round-3 plan R2: a single-chunk GPU fold is read back only partly and
    // finished on the device; with the desktop observing, the green planes'
    // totals its accumulator view reads come back too.
    worker.device_finish =
        device_finish_wanted(worker.gpu_active(), &repairs)?.then(|| progress.observer().is_some());
    // `STREHL_FINISH_CHECK`, read (and a typo refused) once per pass.
    let finish_checked = finish_check()?;
    worker.finish_check = finish_checked;
    // Several canonical chunks and no half-stacks: the second accumulator
    // takes every chunk after the first; without room for it, finish on the
    // CPU as before.
    #[cfg(feature = "gpu")]
    if worker.device_finish.is_some()
        && canonical_chunks > 1
        && worker.alt.is_none()
        && let Some(gpu) = worker.gpu.as_mut()
        && gpu.accumulators() < 2
        && let Err(e) = gpu.add_second_accumulator()
    {
        eprintln!("device finish   : off -- {e}");
        worker.device_finish = None;
    }
    if worker.seen.is_some() && worker.gpu_active() {
        pits::card_can(worker.gpu_prep, worker.device_finish.is_some(), finish_checked)?;
    }
    let mut merged: Option<BandMerge> = None;
    let mut merged_alt: Option<BandMerge> = None;
    let mut folded_total = 0usize;
    let mut beta_sum: Vec<f64> = Vec::new();
    let mut beta_n = 0usize;
    progress.stage("merge");
    // Decode ahead of the fold on dedicated threads (see `decode_ahead`). The
    // temporal consumer reads frames in its own pattern and keeps on-demand
    // decoding.
    let fold_plan = if temporal_active {
        Vec::new()
    } else {
        fold_decode_plan(paths.len())
    };
    let original_source = source;
    // Under GPU preparation decoding bounds the fold, and its decoders run
    // side by side: each decodes its file on its own thread, cache-resident.
    source.decode_serially(worker.gpu_prep);
    let decoders = decode_ahead::decoders(worker.gpu_prep);
    let window = decode_ahead::window(lookahead, decoders);
    // Plan X4: the decoders plan each frame's highlight fusion as they
    // decode it (`highlight_fusion::warm`), with the placements its gather
    // will use.
    if let Some(map) = warps {
        crate::highlight_fusion::begin_pass(
            paths,
            &fold_plan,
            (0..paths.len()).map(|q| placement_of(map, q)).collect(),
            domain.full,
            [
                domain.rect.x,
                domain.rect.y,
                domain.rect.width,
                domain.rect.height,
            ],
            colour_carry::active(),
            window,
        );
    }
    let ahead = decode_ahead::DecodeAhead::new(original_source, fold_plan, window);
    if worker.gpu_prep {
        eprintln!(
            "decode ahead    : {decoders} decoder threads (frame preparation is on the GPU, so the CPU decodes)"
        );
    }
    let source = &ahead;
    // The read-ahead shelf's pass: this fold's, or the one the preview's
    // hand-off opened for it (Q12). Its end, below, closes it.
    strehl_raw::preload::open();
    let running = decode_ahead::Running::new();
    fold_trace::begin()?;
    let t_trace = Instant::now();
    std::thread::scope(|scope| -> Result<()> {
        let pin = worker.gpu_prep;
        for i in 0..decoders {
            let ahead = &ahead;
            let guard = running.start(decode_ahead::FoldThread::Decoder);
            scope.spawn(move || {
                let _running = guard;
                // Measured where decoding bounds the fold: GPU preparation.
                if pin {
                    decode_ahead::pin_decoder(i, decoders);
                }
                ahead.run_decoder()
            });
        }
        for _ in 0..original_source.prefetchers() {
            let guard = running.start(decode_ahead::FoldThread::Prefetcher);
            scope.spawn(|| {
                let _running = guard;
                ahead.run_prefetcher(decode_ahead::PREFETCH_AHEAD)
            });
        }
        // Hunt log Q45: should the fold panic, its pass ends on the way out
        // as below, or the scope would wait on decoders waiting for room.
        let _end_on_unwind = ahead.end_on_unwind();
        let fold_result = fold_pool.install(|| -> Result<()> {
            #[cfg(feature = "temporal-energy")]
            if temporal_active {
                let result = temporal_cpu::fold(
                    source,
                    &mut worker,
                    levels,
                    &noise,
                    warps,
                    defect,
                    progress.observer(),
                    paths.len(),
                    per_chunk,
                    temporal_mode,
                    None,
                )?;
                merged = Some(result.merge);
                folded_total = result.folded_total;
                beta_sum = result.beta_sum;
                beta_n = result.beta_n;
                return Ok(());
            }
            let mut slots: Vec<FramePrep> = (0..lookahead.min(per_chunk))
                .filter(|_| lookahead > 1)
                .map(|_| FramePrep::new(domain, cfg))
                .collect();
            let mut chunks = paths.chunks(per_chunk).enumerate().peekable();
            while let Some((chunk_index, chunk)) = chunks.next() {
                let mut folded = 0usize;
                let first = chunk_index * per_chunk;
                #[cfg(feature = "gpu")]
                let gpu_pipelined = worker.gpu_prep;
                #[cfg(not(feature = "gpu"))]
                let gpu_pipelined = false;
                ensure!(
                    !(gpu_pipelined && axial_colour::is_active()),
                    "{}=on cannot combine with GPU frame preparation (STREHL_GPU_FOLD)",
                    axial_colour::ENV
                );
                ensure!(
                    !(worker.gpu_active() && depth_guide::active().is_some()),
                    "{}=depth cannot combine with the GPU fold (STREHL_GPU_FOLD)",
                    depth_guide::ENV
                );
                if gpu_pipelined {
                    #[cfg(feature = "gpu")]
                    {
                        folded = worker.fold_chunk_gpu(
                            source,
                            first..first + chunk.len(),
                            levels,
                            &noise,
                            warps,
                            &progress,
                        )?;
                    }
                } else if slots.is_empty() {
                    for offset in 0..chunk.len() {
                        let index = first + offset;
                        progress.frame_started(index);
                        let accepted = worker.fold_observed(
                            source,
                            index,
                            levels,
                            &noise,
                            warps,
                            defect,
                            progress.observer(),
                        )?;
                        progress.frame_finished(index, accepted);
                        if accepted {
                            folded += 1;
                            if live_view {
                                progress.live_accumulator(merged.as_ref(), &worker.merge, index);
                            }
                        }
                    }
                } else {
                    let indices: Vec<usize> = (first..first + chunk.len()).collect();
                    // Two half-size slot sets: while one set's frames are folded in
                    // index order, the next batch is prepared into the other set.
                    // A single slot cannot be split, so it degenerates to
                    // prepare-then-fold.
                    let half = (slots.len() / 2).max(1);
                    let batches: Vec<&[usize]> = indices.chunks(half).collect();
                    let prepare_batch = |set: &mut [FramePrep], batch: &[usize]| -> Result<()> {
                        for &index in batch {
                            progress.frame_started(index);
                        }
                        set[..batch.len()]
                            .par_iter_mut()
                            .zip(batch.par_iter())
                            .try_for_each(|(slot, &index)| {
                                slot.prepare(
                                    domain,
                                    source,
                                    index,
                                    levels,
                                    &noise,
                                    warps,
                                    defect,
                                    progress.observer(),
                                )
                            })
                    };
                    let (set_a, set_b) = slots.split_at_mut(half);
                    let pipelined = !set_b.is_empty();
                    for (b, batch) in batches.iter().enumerate() {
                        let (current, next): (&mut [FramePrep], &mut [FramePrep]) =
                            if !pipelined || b % 2 == 0 {
                                (&mut *set_a, &mut *set_b)
                            } else {
                                (&mut *set_b, &mut *set_a)
                            };
                        if b == 0 || !pipelined {
                            prepare_batch(current, batch)?;
                        }
                        let following = batches.get(b + 1).filter(|_| pipelined);
                        let current: &[FramePrep] = current;
                        // Fold strictly in index order: the same additions, in
                        // the same order, as the serial loop above.
                        let mut fold_batch = || -> Result<usize> {
                            let mut accepted = 0usize;
                            for (slot, &index) in current.iter().zip(batch.iter()) {
                                if slot.accepted {
                                    worker.add_prepared(slot, index, progress.observer())?;
                                }
                                progress.frame_finished(index, slot.accepted);
                                if slot.accepted {
                                    accepted += 1;
                                    if live_view {
                                        progress.live_accumulator(
                                            merged.as_ref(),
                                            &worker.merge,
                                            index,
                                        );
                                    }
                                }
                            }
                            Ok(accepted)
                        };
                        let (accepted, prepared) = match following {
                            Some(next_batch) => {
                                rayon::join(fold_batch, || prepare_batch(next, next_batch))
                            }
                            None => (fold_batch(), Ok(())),
                        };
                        folded += accepted?;
                        prepared?;
                    }
                }
                folded_total += folded;
                if beta_sum.len() < worker.beta_sum.len() {
                    beta_sum.resize(worker.beta_sum.len(), 0.0);
                }
                for (acc, value) in beta_sum.iter_mut().zip(&worker.beta_sum) {
                    *acc += value;
                }
                beta_n += worker.beta_n;
                // Every fold's admission maps, before the chunk's totals are
                // read and its stack maps reported.
                #[cfg(feature = "gpu")]
                if let (Some(gpu), Some(observer)) = (worker.gpu.as_mut(), progress.observer()) {
                    emit_gpu_support(gpu, observer, worker.merge.sizes(), true);
                }
                // The last plane is in: the buffers kept for the next planes'
                // files, and the highlight groups no plane needs now, go
                // before the finish asks for memory of its own (about 6 GB at
                // 61 MP; a render's peak stood here).
                if chunks.peek().is_none() {
                    let spare = ahead.take_spare();
                    let companions = crate::highlight_fusion::idle();
                    later(move || {
                        drop(spare);
                        drop(align_cmd::take_spare_members());
                        companions();
                    });
                }
                // A single-chunk restoration fold leaves its accumulators in
                // the worker; they are moved out after the fold, so no empty
                // replacement is allocated beside them. Under a GPU fold the
                // totals are on the device and are read back here.
                if worker.gpu_active()
                    || !(halves_wanted() && chunks.peek().is_none() && merged.is_none())
                {
                    #[cfg(feature = "gpu")]
                    if fold_trace::on()
                        && let Some(gpu) = worker.gpu.as_ref()
                    {
                        fold_trace::time(fold_trace::Step::DeviceDrain, || gpu.wait_idle());
                    }
                    fold_trace::time(fold_trace::Step::Finish, || {
                        worker.finish_chunk(&mut merged, &mut merged_alt)
                    })?;
                }
                if let Some(acc) = merged.as_ref() {
                    progress.accumulator(
                        acc,
                        (chunk_index * per_chunk + chunk.len()).saturating_sub(1),
                        chunk_index,
                        paths.len().div_ceil(per_chunk),
                    );
                }
                if chunks.peek().is_some() {
                    worker.reset_chunk();
                }
            }
            Ok(())
        });
        ahead.stop();
        crate::highlight_fusion::end_pass();
        // Files read for decodes that will not come (a failed fold); wakes
        // any reader waiting for room, and closes the shelf: a reader still
        // running reads nothing more (Q12).
        strehl_raw::preload::clear();
        // The scope now joins the decoders and prefetchers. Should that take
        // a minute, say what it waits on (a line only: Q12's hang used to
        // wait here forever with nothing said).
        let running = &running;
        scope.spawn(move || {
            running.watch(
                std::time::Duration::from_secs(60),
                || strehl_raw::preload::status().to_string(),
                |line| eprintln!("{line}"),
            )
        });
        fold_result
    })?;
    fold_trace::report(t_trace.elapsed().as_secs_f64());
    // Review 2026-12-07 section 3: the render's group checks end with its
    // fold, so the device's group-check slots (about 2.2 GB at 61 MP) are
    // let go now, not held through the restoration and the rest of the
    // process. A lateral-colour preview keeps them for the main pass.
    #[cfg(feature = "gpu")]
    if !ca_refine::preview_active() {
        strehl_gpu::group_check::release_slots();
    }
    // GS3: the device's glint layer totals, read back once.
    #[cfg(feature = "gpu")]
    if glint_layer::active()
        && worker.gpu_prep
        && let Some(gpu) = worker.gpu.as_mut()
    {
        let t = Instant::now();
        let (num, den, frames) = gpu
            .glint_totals()
            .map_err(|e| anyhow::anyhow!("glint layer: {e}"))?;
        glint_layer::set_totals(num, den, frames);
        if glint_layer::lines().is_some() {
            let lines = gpu.glint_lines();
            glint_layer::set_lines(lines.map_err(|e| anyhow::anyhow!("glint layer: {e}"))?);
        }
        glint_layer::trace("the device's totals read back", t);
    }
    // The lateral-colour preview's fold is done; the main pass reads every
    // frame next. Its first files are read now, while the preview collapses
    // and measures (the drive is otherwise idle then), into the readers'
    // hand-off the main pass's decoders take them from (plan stage Q10).
    // Reading only: the main pass decodes them as it would have.
    if ca_refine::preview_active() && worker.gpu_prep {
        let ahead: Vec<PathBuf> = (0..paths.len())
            .filter(|&i| frame_parity_keeps(i).unwrap_or(true))
            .take(MAIN_READ_AHEAD_PLANES)
            .flat_map(|i| original_source.files_of(i))
            .filter(|p| strehl_raw::takes_preloaded(p))
            .collect();
        // The main pass's shelf, opened now; when that pass ends this thread
        // reads nothing more (Q12: it used to fill the shelf after the end).
        let pass = strehl_raw::preload::open();
        let _ = std::thread::Builder::new()
            .name("strehl-read-ahead".into())
            .spawn(move || {
                for p in ahead {
                    strehl_raw::preload::fetch_for(pass, &p);
                }
            });
    }
    let (hashed, trusted) = strehl_raw::trust::take_counts();
    if hashed + trusted > 0 {
        eprintln!(
            "archive checks  : {hashed} decodes verified against their SHA-256 (and recorded), \
             {trusted} vouched for by a transfer receipt or an earlier verification ({}=always \
             verifies every decode)",
            strehl_raw::trust::ARCHIVE_VERIFY_ENV
        );
    }
    if worker.gpu_prep {
        let ([cache, drive, buffered], bytes, busy) = strehl_raw::preload::take_stats();
        if cache + drive + buffered > 0 {
            eprintln!(
                "file reads      : {} from the file cache, {} from the drive unbuffered, {} buffered; \
                 {:.1} GB, {:.1} reader-seconds ({})",
                cache,
                drive,
                buffered,
                bytes as f64 / 1e9,
                busy.as_secs_f64(),
                strehl_raw::preload::READ_MODE_ENV
            );
        }
    }
    let source = original_source;
    source.decode_serially(false);
    if let Some(guard) = preview_tap {
        depth_guide::finish_preview_tap();
        drop(guard);
    }
    // The depth map from the energies the fold recorded; the planned tiles'
    // reference frames are then prepared again exactly as the fold prepared
    // them (the pre-pass route keeps them as the fold passes), below.
    let reference_ca = if tap.is_some() {
        depth_guide::finish_tap()?;
        drop(tap);
        // O1: the measured depth map beside the output, when asked for.
        if let Some(out) = opts.out.as_deref() {
            let g = domain.analysis();
            let cover = alignment.as_ref().map_or((None, [0, 0]), |(map, _, fit)| {
                let p = map.geometry();
                (Some(*fit), [p.width, p.height])
            });
            depth_guide::write_map(
                out,
                paths,
                [domain.rect.x, domain.rect.y],
                [g.width, g.height],
                cover,
            )?;
        }
        // The lateral-colour profile the gather composes each channel with,
        // for planning the rows it reads.
        let ident = strehl_raw::identity_cached(&paths[0]);
        Some(strehl_core::optics::profile_for_capture_env(
            ident.model.as_deref(),
            ident.lens_type3,
        )?)
    } else {
        None
    };
    // The device that holds a device-finish pass's totals (round-3 plan R2).
    let mut device = take_finish_device(&mut worker);
    let seen = worker.seen.take();
    let g = domain.analysis();
    // `STREHL_FINISH_CHECK=1`: the CPU's finish of every total, read back.
    let mut check_full: Option<BandMerge> = worker.check_merged.take();
    let mut second_reader = None;
    if seen.is_some() && device.is_some() {
        // It prepares the planes of the second read as it did those of the first.
        if merged.is_none() && folded_total > 0 {
            let nothing = no_merge(&worker.merge);
            merged = Some(std::mem::replace(&mut worker.merge, nothing));
            merged_alt = worker.alt.take();
        }
        second_reader = Some(worker);
    } else if merged.is_none() && folded_total > 0 {
        let BandWorker {
            merge: whole, alt, ..
        } = worker;
        merged = Some(whole);
        merged_alt = alt;
    } else {
        // The device's buffers and the worker's host state are freed beside
        // the tail (0.3-0.4 s per pass, MEASURED 2026-11-18).
        drop_later(worker);
    }
    let mut merge = merged.context("no frames were folded")?;
    // `STREHL_OPTICAL_RESTORE` with a half-stack that folded nothing (a stack
    // of one frame): there is no noise to measure. Fold the halves together
    // and restore nothing.
    if let Some(dev) = device.as_mut()
        && merged_alt
            .as_ref()
            .is_some_and(|odd| odd.frames() == 0 || merge.frames() == 0)
    {
        // A half-stack folded nothing: finish on the CPU as before.
        let odd = merged_alt.take().expect("checked above");
        let host_odd = host_merge(dev, 1, &odd, g)?;
        merge = host_merge(dev, 0, &merge, g)?;
        merged_alt = Some(host_odd);
        drop_later(device.take());
    }
    if let Some(odd) = merged_alt.take_if(|odd| odd.frames() == 0 || merge.frames() == 0) {
        if odd.frames() > 0 {
            if merge.frames() == 0 {
                merge = odd;
            } else {
                merge.absorb(&odd);
            }
        }
        let why = "a half-stack folded no frames (the restoration needs at least two)";
        if optical_restore::defaulted() {
            optical_restore::abandon_half(why);
        } else {
            anyhow::bail!("{}=on: {why}", optical_restore::ENV);
        }
    }
    // The reference tiles are gathered after the collapse (below), once the
    // planes the restoration measures are known.
    let halves = merged_alt.take();
    if let Some(mut odd) = halves {
        // `STREHL_OPTICAL_RESTORE`: `merge` holds every second folded
        // frame and `odd` the others. Finish each half, then fold them into
        // the full stack.
        let t_halves = Instant::now();
        let mut ws = Workspace::new(&sizes);
        let (even_planes, odd_planes) = match device.as_mut() {
            Some(dev) => {
                // The host's part of each half's finish (the blend
                // maps), side by side; the device resolves and collapses.
                let (even_plan, odd_plan) =
                    rayon::join(|| merge.finish_plan(), || odd.finish_plan());
                device_share_evidence(dev)?;
                let even_planes = device_finish(dev, 0, &even_plan)?;
                let odd_planes = device_finish(dev, 1, &odd_plan)?;
                if finish_checked {
                    let mut host_even = host_merge(dev, 0, &merge, g)?;
                    let host_odd = host_merge(dev, 1, &odd, g)?;
                    same_planes(
                        &host_even.finish(&mut ws),
                        &even_planes,
                        "the even half-stack",
                    )?;
                    same_planes(&host_odd.finish(&mut ws), &odd_planes, "the odd half-stack")?;
                    host_even.absorb(&host_odd);
                    check_full = Some(host_even);
                }
                device_absorb(dev)?;
                merge.absorb_device_finish(&odd);
                (even_planes, odd_planes)
            }
            None => {
                merge.share_relative_evidence(&mut odd);
                let even_planes = merge.finish(&mut ws);
                let odd_planes = odd.finish(&mut ws);
                merge.absorb(&odd);
                (even_planes, odd_planes)
            }
        };
        drop_later(odd);
        dump_halves(sizes[0], &even_planes, &odd_planes)?;
        fusion_calibrated::route_halves(even_planes, odd_planes);
        eprintln!(
            "half-stacks     : alternate folded frames finished separately for the optical              restoration's noise measurement ({:.1} s)",
            t_halves.elapsed().as_secs_f64()
        );
    }
    ensure!(
        folded_total > 0,
        "every frame was refused by the alignment solve"
    );
    let fold_secs = t_fold.elapsed().as_secs_f64();
    eprintln!();
    if defect_plan.is_some() {
        crate::stack::print_and_check_defects(&defect_tally)?;
    }
    eprintln!(
        "folded          : {folded_total} / {} frames in {fold_secs:.1} s ({:.2} s per frame, \
         {workers} execution threads)",
        paths.len(),
        fold_secs / folded_total as f64
    );
    eprintln!(
        "band noise gain : {}",
        merge
            .band_gain()
            .all()
            .iter()
            .map(|b| format!("{b:.4}"))
            .collect::<Vec<_>>()
            .join(" ")
    );
    eprintln!(
        "                  (E[L_k^2] / sigma_0^2, MEASURED on these operators, not derived.)"
    );
    if beta_n > 0 {
        let white = merge.band_gain().all();
        let gate_floor_env = gatefloor::GATE_FLOOR_ENV;
        eprintln!(
            "measured floor  : {}",
            beta_sum
                .iter()
                .map(|s| format!("{:.4}", s / beta_n as f64))
                .collect::<Vec<_>>()
                .join(" ")
        );
        eprintln!(
            "                  x white       : {}",
            beta_sum
                .iter()
                .zip(white)
                .map(|(s, w)| format!("{:.4}", (s / beta_n as f64) / f64::from(*w)))
                .collect::<Vec<_>>()
                .join(" ")
        );
        if temporal_active {
            eprintln!(
                "                  Original beta sums / {beta_n} frames with any finite beta prefix. Missing later-prefix contributions are zero in this aggregate.\n                  Finest-two admission uses temporal complete E/F; this aggregate is neither a per-band valid-measurement mean nor the effective filtered floor."
            );
        } else {
            eprintln!(
                "                  THE FLOOR THE GATE ACTUALLY USED, averaged over {beta_n} warped\n  \
                                frames. The line above it is the white-noise constant, which is\n  \
                                exact only for an UNWARPED frame; resampling correlates \
             neighbours\n                  and moves the per-band split. Bands past this list \
             kept the constant.\n                  {gate_floor_env}=white restores it everywhere."
            );
        }
    }
    eprintln!(
        "{} : {}",
        if opts.pyramid.admission == AdmissionMode::FloorPedestalV1 {
            "weight fallback"
        } else {
            "averaged       "
        },
        merge
            .averaged_fraction()
            .iter()
            .map(|f| format!("{:.1}%", 100.0 * f))
            .collect::<Vec<_>>()
            .join(" ")
    );
    if opts.pyramid.admission == AdmissionMode::FloorPedestalV1 {
        eprintln!(
            "                  FloorPedestalV1 experimental: zero-total-weight fallback fraction.\n\
                              Positive equal weights also average; this is not an averaging fraction."
        );
    } else {
        eprintln!(
            "                  per level, the fraction of coefficients where NO frame cleared the \
         noise\n                  floor and the merge therefore averaged instead of selecting. \
         Near 0%\n                  everywhere would mean the gate is not gating and this is a \
         naive\n                  pyramid stacker."
        );
    }
    eprintln!();

    // ---- collapse and write ----------------------------------------------
    let Some(path) = &opts.out else {
        eprintln!(
            "no --out        : nothing written. This arm has no measurement report of its own \
             yet, so a\n                  run without --out only proves the fold completes."
        );
        eprintln!("total           : {:.1} s", t_start.elapsed().as_secs_f64());
        #[cfg(feature = "native-pyramid-profile")]
        native_pyramid_profile::publish(serde_json::json!({
            "prologue_wall_seconds":prologue_secs,"alignment_wall_seconds":align_secs,
            "fold_wall_seconds":fold_secs,"collapse_write_wall_seconds":null,
            "total_before_profile_publication":t_start.elapsed().as_secs_f64()
        }))?;
        return Ok(());
    };
    progress.stage("render");
    let t_out = Instant::now();
    let mut ws = Workspace::new(&sizes);
    progress.render_step("reconstruct", "started");
    // What a window being filled keeps of the merge, before that is let go.
    let mut gate = None;
    let (mut planes, ensemble_report) = match device.as_mut() {
        Some(_) if let (Some(seen), Some(reader)) = (seen.as_ref(), second_reader.take()) => {
            gate = window::rect().map(|_| merge.gate_thresholds());
            let plan = merge.finish_plan();
            let nothing = no_merge(&merge);
            let first = std::mem::replace(&mut merge, nothing);
            let shots = pits::Shots {
                source,
                paths,
                domain,
                cfg,
                levels,
                noise: &noise,
                warps,
                defect,
            };
            let dev = device.take().expect("matched above");
            let mended = shots.read_again_on_card((reader, dev), first, &plan, seen, &pool)?;
            pits::write_mask(opts, path, &mended, g.width)?;
            (mended.light, plan.report)
        }
        None if let Some(seen) = seen => {
            gate = window::rect().map(|_| merge.gate_thresholds());
            let plan = merge.finish_plan();
            let nothing = no_merge(&merge);
            let first = std::mem::replace(&mut merge, nothing);
            let shots = pits::Shots {
                source,
                paths,
                domain,
                cfg,
                levels,
                noise: &noise,
                warps,
                defect,
            };
            let mended = shots.read_again(first, &plan, seen, lookahead, &pool)?;
            pits::write_mask(opts, path, &mended, g.width)?;
            (mended.light, plan.report)
        }
        Some(dev) => {
            ensure!(seen.is_none(), "the second read has no reader on the card");
            let plan = merge.finish_plan();
            let planes = device_finish(dev, 0, &plan)?;
            if let Some(host) = check_full.take() {
                let (cpu, report) = host.finish_with_report(&mut ws);
                same_planes(&cpu, &planes, "the stack")?;
                ensure!(
                    report == plan.report,
                    "{FINISH_CHECK_ENV}: the ensemble report differs"
                );
                drop_later(host);
                eprintln!(
                    "finish check    : the device's finish is bit-identical to the CPU's ({FINISH_CHECK_ENV})"
                );
            }
            drop_later(device.take());
            (planes, plan.report)
        }
        None => merge.finish_with_report(&mut ws),
    };
    if let Some(levels) = ensemble_report {
        if let Some(n_ref) = strehl_core::pyramid::ensemble_n_ref() {
            eprintln!(
                "ensemble depth  : STREHL_ENSEMBLE_N_REF={n_ref}: coherence thresholds below scaled by max(1, N / {n_ref}) at use"
            );
        }
        if strehl_core::pyramid::noise_unit_min() != strehl_core::pyramid::NOISE_UNIT_MIN_DEFAULT {
            eprintln!(
                "noise unit      : STREHL_NOISE_UNIT_MIN={} DN^2 (default {})",
                strehl_core::pyramid::noise_unit_min(),
                strehl_core::pyramid::NOISE_UNIT_MIN_DEFAULT
            );
        }
        for l in levels {
            let t = l.thresholds;
            eprintln!(
                "ensemble band {} : {:.1}% of coefficients averaged, mean selection {:.3}, \
                 measured noise {} of the model; null {} \
                 -- dominance {:.2}..{:.2}, coherence {:.2}..{:.2}, wide {:.3}..{:.3}",
                l.level,
                100.0 * l.averaged,
                l.mean_blend,
                l.noise_unit.map_or("-".into(), |u| format!("{u:.3}")),
                if t.measured { "measured" } else { "parametric" },
                t.dominance.0,
                t.dominance.1,
                t.coherence.0,
                t.coherence.1,
                t.wide.0,
                t.wide.1
            );
        }
    }
    drop(ws);
    window::seal(
        || gate.unwrap_or_else(|| merge.gate_thresholds()),
        &planes,
        g.width,
    )?;
    drop(merge);
    ensure!(
        planes.len() == colour_carry::band_planes(),
        "the band merge returned {} planes, not {}",
        planes.len(),
        colour_carry::band_planes()
    );
    // GS3: the glint layer where its mask is positive (`glint_layer`).
    glint_layer::prepare(&planes, g.width, g.height)?;

    #[cfg(feature = "native-boundary-radiance")]
    observed_source.finish(&mut planes)?;
    #[cfg(all(test, feature = "native-direct-planes"))]
    source.observe_direct_collapsed(&planes)?;
    if repairs.active() {
        progress.render_step("region-repair", "started");
        pool.install(|| {
            repairs.apply(
                &mut planes,
                region_repair::RepairContext {
                    source,
                    domain,
                    config: cfg,
                    levels,
                    noise: &noise,
                    warps,
                    defect,
                    per_chunk,
                    progress: progress.observer(),
                },
            )
        })?;
        progress.render_step("region-repair", "finished");
    }
    // `STREHL_FUSION=calibrated`: the election pass keeps its planes and
    // writes nothing; the fusion pass is calibrated against them here, with
    // its half-stacks, before the restoration measures it.
    if fusion_calibrated::election_pass() {
        fusion_calibrated::keep(planes)?;
        return Ok(());
    }
    if fusion_calibrated::fusion_pass() {
        fusion_calibrated::combine(&mut planes, analysis_geom.width, analysis_geom.height)?;
    }
    // `STREHL_GUIDE_TONE` (default off; survey N4): the coarsest bands and
    // the base from the stack's stopped-down guide frames. Off, it returns
    // before reading anything. Not on a lateral-CA preview, which only
    // measures channel alignment and writes nothing.
    if crate::guide_tone::mode()? != crate::guide_tone::Mode::Off
        && !ca_refine::preview_active()
    {
        let sites: Vec<(usize, usize, usize)> = BAND_PLANE_OFFSETS
            .iter()
            .map(|&(dx, dy)| (dx, dy, align_cmd::rggb_channel_index(dx, dy)))
            .chain(
                align_cmd::CARRIED_SITES
                    .iter()
                    .copied()
                    .filter(|_| planes.len() > BAND_PLANES),
            )
            .collect();
        crate::guide_tone::apply_if_requested(crate::guide_tone::Inputs {
            planes: &mut planes,
            sites,
            width: analysis_geom.width,
            height: analysis_geom.height,
            origin: (domain.rect.x, domain.rect.y),
            pin: levels.white - levels.black,
            stack_dir: &opts.dir,
        })?;
    }
    progress.reconstruction(&planes, sizes[0], paths.len() - 1, folded_total);
    progress.render_step("reconstruct", "finished");
    // The optical restoration's reference tiles, now that the planes it
    // measures are final (nothing below changes them). A planned tile with a
    // merged sample near clipping is refused by the restoration whatever its
    // references hold, so only the other tiles' frames are prepared again:
    // 147 of 200 planned tiles on the butterfly, 163 on the green scarab
    // (perf lane, experiments/software-round-2026-12-07/perf.md). Before, the
    // gather ran beside the half-stacks for every planned tile.
    // The lateral-colour preview's own merged planes: the tiles near clipping
    // in them are not predicted for capture (the restoration refuses such
    // tiles; see `optical_restore::PREDICT_ENV`).
    if ca_refine::preview_active() {
        optical_restore::keep_cool_predictions(&planes, g.width, levels.range())?;
    }
    if let Some(ca) = reference_ca {
        optical_restore::refuse_hot_tiles(&planes, levels.range())?;
        gather_restoration_references(
            source, domain, cfg, levels, &noise, warps, ca, workers, &pool,
        )?;
    }

    // The confidence map, if asked for. Deliberately AFTER `finish` and before
    // the write: the question it answers is about the merged output, so the
    // merged output has to exist first, and reporting it before the image is
    // written means a run that fails to write still leaves the evidence.
    // Not for a lateral-CA preview: it writes nothing, and its map (a second
    // pass over every frame, 82 s on the A7CR scarab stack) was overwritten
    // by the render's own.
    if let Some(cpath) = confidence_map_path(opts).filter(|_| !ca_refine::preview_active()) {
        let t_conf = Instant::now();
        let px = analysis_geom.pixels();
        let mut merged_luma = vec![0.0f32; px];
        for i in 0..px {
            merged_luma[i] = 0.5 * (planes[1][i] + planes[2][i]);
        }
        let debug_dir = std::env::var("STREHL_CONFIDENCE_DEBUG").ok();
        let conf = if let Some(dir) = &debug_dir {
            // One traversal, not two: the debug pass computes the shipped
            // statistic alongside every rival candidate, so the map still
            // comes from the same observations it would otherwise have come
            // from. The rivals need a noise yardstick; the shipped statistic
            // is a rank and does not.
            let mut var = vec![0.0f32; px];
            luma_variance(&merged_luma, &noise, &mut var);
            let sigma: Vec<f32> = var.iter().map(|v| v.max(1.0).sqrt()).collect();
            let c = confidence_debug_pass(
                source,
                paths,
                domain,
                levels,
                warps,
                defect,
                &merged_luma,
                &sigma,
                per_chunk,
            )?;
            write_confidence_debug(Path::new(dir), &c, &merged_luma, &sigma, analysis_geom)?;
            Centrality {
                below: c.below,
                seen: c.seen,
            }
        } else if let Some(observer) = progress.observer() {
            confidence_pass_observed(
                source,
                paths,
                domain,
                levels,
                warps,
                defect,
                &merged_luma,
                confidence_chunk(paths.len(), per_chunk, domain, frame_bytes),
                Some(observer),
            )?
        } else {
            confidence_pass(
                source,
                paths,
                domain,
                levels,
                warps,
                defect,
                &merged_luma,
                confidence_chunk(paths.len(), per_chunk, domain, frame_bytes),
            )?
        };
        if let Some(parent) = cpath.parent() {
            std::fs::create_dir_all(parent).ok();
        }
        write_confidence_map(&cpath, &conf, analysis_geom)?;
        eprintln!(
            "                  second pass over {} frames in {:.1} s ({} at a time)",
            paths.len(),
            t_conf.elapsed().as_secs_f64(),
            paths.len().div_ceil(confidence_chunk(
                paths.len(),
                per_chunk,
                domain,
                frame_bytes
            ))
        );
        eprintln!();
    }

    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent).ok();
    }
    // `STREHL_PLACEMENT_CHECK` (default off; survey Q6): every frame gathered
    // again as the fold gathered it and registered against these planes where
    // it is the in-focus frame. Reads the planes; writes only its report.
    placement_check::run_if_requested(
        source,
        placement_check::Inputs {
            paths,
            domain,
            levels,
            warps,
            defect,
            frame_bytes,
            planes: &planes,
            out: path,
        },
    )?;
    let restore = match (
        strehl_core::restore::gain_cap_from_env(),
        alignment.as_ref(),
    ) {
        (Some(cap), Some((m, _, _))) => {
            ensure_restoration_supported(m.resampler())?;
            Some(strehl_core::restore::RestorePlan {
                resampler: m.resampler(),
                gain_cap: cap,
                noise: &noise,
            })
        }
        _ => None,
    };
    write_merged_observed(
        Merged::Bands {
            domain,
            planes: &planes,
        },
        levels,
        wb,
        xyz_to_cam.as_ref(),
        opts.space,
        opts.demosaic,
        exposure,
        restore,
        path,
        progress.observer(),
        opts.linear_master.as_deref(),
        repairs.applied_recipe(),
    )?;
    window::leave(&window::Shot {
        wb,
        matrix: xyz_to_cam.as_ref(),
        exposure,
        space: opts.space,
        beyond: finish_beyond_a_window(opts)?,
        noise: &noise,
        stack: &opts.dir,
        master: opts.linear_master.as_deref(),
    });
    #[cfg(feature = "temporal-energy")]
    if temporal_active {
        temporal_cpu::write_receipt(
            path,
            opts.linear_master.as_deref(),
            serde_json::json!({
                "schema":"strehl-experimental-temporal-energy-v1",
                "experiment":"REA-a7c2-2026-10-24-d",
                "status":"photographic falsifier; not default admission",
                "mode":format!("{temporal_mode:?}"),
                "kernel":[0.25,0.5,0.25], "filtered_ac_bands":if paths.len() < 3 { 0 } else { (sizes.len()-1).min(2) },
                "fields":"energy and complete gate*beta*variance, before rectification",
                "placebo":"ShiftNeighbors reads neighbor(y,(x+max(1,8>>k))%width); center unchanged",
                "unchanged":"original coefficients, bands >=2, base, hull, fallback, endpoints and N<3",
                "known_failure":"weak single-frame focus detail can be erased",
                "support_limitation":"frame count does not establish broad focus support",
                "rejected_scope":["unplaced sources","region repair","sensor master","non-Mean base or fallback",
                    "non-SoftPower/HardFloor","active spatial correction","independent coefficient rewrites"],
                "merge_config":format!("{cfg:?}"),
                "resolved_exponents":(0..sizes.len()-1).map(|k|cfg.exponent_at(k,sizes.len()-1)).collect::<Vec<_>>(),
                "source_order_paths":paths,
                "source_identity_scope":"ordered paths and resolved map; source content hashes belong to the external run receipt",
                "source_count":paths.len(), "folded_count":folded_total,
                "canonical_chunks":canonical_chunks,"sources_per_chunk":per_chunk,"execution_threads":workers,
                "resolved_warp_map":alignment.as_ref().map(|(map,_,_)|map.to_text()),
                "alignment_anchor_index":alignment.as_ref().map(|(map,_,_)|map.provenance().reference),
                "full_resolution_gather":align_cmd::fullres_gather_enabled(),
                "measured_beta_frames":beta_n,
                "original_beta_sum_over_any_beta_frames":beta_sum.iter().map(|s|s/beta_n.max(1) as f64).collect::<Vec<_>>(),
                "beta_note":"denominator counts frames with any finite beta prefix; missing later-prefix contributions are zero in this aggregate; not a per-band valid-measurement mean or the effective filtered complete floor",
                "domain":format!("{:?}",domain),
            }),
        )?;
    }
    if let Some(provenance) = sensor_provenance {
        let warp_text = alignment.as_ref().map(|(map, _, _)| map.to_text());
        let process = serde_json::json!({
            "backend":"pyramid", "merge_config":format!("{cfg:?}"),
            "noise_model":format!("{noise:?}"), "noise_provenance":provenance_line(&noise),
            "cover_requested":format!("{:?}",opts.cover),
            "cover_applied":alignment.as_ref().map(|(_,_,fit)|format!("{fit:?}")),
            "alignment_source":alignment.as_ref().map(|(_,how,_)|how),
            "alignment_anchor_index":alignment.as_ref().map(|(map,_,_)|map.provenance().reference),
            "resolved_warp_map":warp_text,
            "full_resolution_gather":align_cmd::fullres_gather_enabled(),
            "lateral_ca":ca_status_line(&paths[0]),
            "defect_correction":defect_plan.as_ref().map(|p|p.describe()),
            "resolved_defect_map":defect_plan.as_ref().map(|p|p.map.to_text()),
            "applied_region_recipe":repairs.applied_recipe(),
            "canonical_chunks":canonical_chunks,"execution_threads":workers,
            "photometric_correction_applied":false,
            "restoration_applied":false,
            "compiled_features":{
                "native_direct_planes":cfg!(feature="native-direct-planes"),
                "native_gpu_gather":cfg!(feature="native-gpu-gather"),
                "native_signed_black":cfg!(feature="native-signed-black"),
                "native_boundary_radiance":cfg!(feature="native-boundary-radiance"),
                "native_sensor_transfer":cfg!(feature="native-sensor-transfer"),
                "native_green_cue":cfg!(feature="native-green-cue")
            }
        });
        #[cfg(feature = "research-lens-warp")]
        let process = if let Some(envelope) = source.lens_envelope() {
            let mut process = process;
            // These similarities alone do not describe the consumed nonlinear pull.
            let diagnostics = process["resolved_warp_map"].take();
            process["virtual_undistorted_similarity_diagnostics"] = diagnostics;
            process["resolved_warp_map"] = serde_json::Value::Null;
            process["research_lens_envelope"] = envelope.clone();
            process["geometry_contract"] = serde_json::json!({
                "pull":"CA_source(F_source(A_runtime(inverse(F_anchor)(native_output))))",
                "placement_status":"unverified",
                "guide_center":"full-active midpoint plus 0.5 native pixel",
                "ca_center":"full-active midpoint",
                "radial_center":"declared default-crop pixel-center midpoint",
                "similarity_diagnostics_are_complete_map":false,
            });
            process["compiled_features"]["research_lens_warp"] = serde_json::Value::Bool(true);
            process
        } else {
            process
        };

        sensor_master::finish(
            opts,
            provenance,
            sensor_master::Geometry {
                full_quad_width: domain.full.width,
                full_quad_height: domain.full.height,
                crop_quad: [
                    domain.rect.x,
                    domain.rect.y,
                    domain.rect.width,
                    domain.rect.height,
                ],
            },
            &planes,
            levels.white - levels.black,
            process,
        )?;
    }
    eprintln!("collapse+write  : {:.1} s", t_out.elapsed().as_secs_f64());
    eprintln!("total           : {:.1} s", t_start.elapsed().as_secs_f64());
    #[cfg(feature = "native-pyramid-profile")]
    native_pyramid_profile::publish(serde_json::json!({
        "prologue_wall_seconds":prologue_secs,"alignment_wall_seconds":align_secs,
        "fold_wall_seconds":fold_secs,"collapse_write_wall_seconds":t_out.elapsed().as_secs_f64(),
        "total_before_profile_publication":t_start.elapsed().as_secs_f64()
    }))?;
    Ok(())
}

#[allow(clippy::too_many_arguments)]
fn report(
    opts: &MergeOptions,
    p2: &Pass2,
    p1: &Pass1,
    geom: PlaneGeometry,
    levels: Levels,
    noise: &NoiseModel,
    middle: u16,
    // The response noise scale the gate was actually denominated in on this
    // run: the compiled-in constant by default, the host-measured scale of the
    // contributed operator under `--focus`.
    focus_noise_sd: f32,
) -> Result<()> {
    eprintln!("--- gate calibration (MEASURED) ---");
    eprintln!(
        "                  n_eff is frames averaged per pixel. Fact 212 measured nwide = 3 at full"
    );
    eprintln!(
        "                  sampling density -- frames within 50% of PEAK HEIGHT, which is a \
         different"
    );
    eprintln!(
        "                  rule from this NOISE gate, so 3 is a target to land near, not to match."
    );
    eprintln!(
        "  gate   tol(DN-norm)     mean n_eff   n_eff=1 %   boundary %   pred sigma gain (model)"
    );
    for e in &p2.est {
        let n_eff = e.n_eff();
        let px = n_eff.len();
        let alone = n_eff.iter().filter(|v| **v <= 1).count() as f64 / px as f64;
        let boundary = (0..px).filter(|i| e.at_bracket_boundary(*i)).count() as f64 / px as f64;
        let mean = e.mean_n_eff();
        eprintln!(
            "  {:5.2}  {:12.6}   {:10.3}   {:8.2}%   {:9.2}%   {:>12.4}x",
            e.gate().threshold,
            e.gate().tolerance(),
            mean,
            100.0 * alone,
            100.0 * boundary,
            e.mean_predicted_sigma_gain(noise, levels.black)
        );
    }
    eprintln!();
    report_target_solve(&p2.est, opts.target_n_eff);

    // The clip census and the photometric bound are correctness statements about
    // the stack, not diagnostics about an ROI, so they must not be gated behind
    // an ROI flag. Reported before the early return for exactly that reason.
    eprintln!();
    report_clip_census(&p1.clip);
    eprintln!();
    report_photometric_sensitivity(
        p1.stats.best_focus(),
        // The gate unit belongs to the operator that produced this field, not
        // to the shipped constant. Under --focus sml-w13 the two differ by
        // 6.6x, and a sensitivity quoted in the wrong unit is a number that
        // reads as evidence and is not.
        focus_noise_sd,
    );
    eprintln!();

    let Some(roi) = opts.flat_roi else {
        eprintln!(
            "flat ROI        : not requested. Pass --flat-roi X,Y,W,H for the noise invariant."
        );
        return Ok(());
    };
    let single = p1
        .flat
        .as_ref()
        .context("the middle frame's flat ROI was never captured")?;

    eprintln!("--- ACCEPTANCE INVARIANT 1 of 2: flat-ROI noise (MEASURED) ---");
    eprintln!(
        "roi             : x {} y {} w {} h {} in plane coordinates",
        roi.x, roi.y, roi.width, roi.height
    );
    let (single_mean, single_sigma) = mean_and_sigma(single);
    let model_sigma = f64::from(noise.green_luma_sigma(single_mean as f32));
    eprintln!(
        "single frame {middle:<3}: raw sd {single_sigma:8.3} DN   mean {single_mean:9.2} DN   \
         (no stacking at all)"
    );
    eprintln!(
        "model predicts  : sigma {model_sigma:8.3} DN for one green-luma sample at that level, \
         so this"
    );
    eprintln!(
        "                  ROI's RAW sd is {:.2}x the noise in it -- that excess is scene, and \
         it is",
        single_sigma / model_sigma
    );
    eprintln!("                  why the raw ratio below is a LEGACY column and not the verdict.");

    // ---- the noise statistic ----------------------------------------------
    let per_frame: Vec<(u16, f64)> = p1
        .flat_frames
        .iter()
        .filter_map(|(i, f)| f.hp_sd.map(|v| (*i, v)))
        .collect();
    let reference = flat_ratio::FlatReference::new(&per_frame);
    match &reference {
        Some(reference) => {
            eprintln!();
            report_hp_reference(reference, model_sigma, "                  ");
            eprintln!(
                "  gate       hp sd DN     HP RATIO   over every frame     n frames   \
                 vs frame {middle} alone"
            );
            for e in &p2.est {
                let s = flat_roi_stats(e, single, roi, geom, levels.black);
                match s.stacked_hp_sd {
                    Some(hp) => {
                        let r = reference.ratio(hp);
                        // The last column is exactly the number the old
                        // convention would have printed: one privileged frame in
                        // the denominator. It is here so fact 441's spread is
                        // visible as a difference, not only as an interval.
                        let privileged = s
                            .single_hp_sd
                            .map(|d| format!("{:.3}x", hp / d))
                            .unwrap_or_else(|| "n/a".into());
                        eprintln!(
                            "  {:5.2}   {:10.3}   {:9.3}x   [{:6.3}x .. {:6.3}x]   {:>8}   \
                             {:>14}",
                            e.gate().threshold,
                            hp,
                            r.median,
                            r.lo,
                            r.hi,
                            reference.frames(),
                            privileged
                        );
                    }
                    None => eprintln!(
                        "  {:5.2}   ROI is smaller than one {}x{} high-pass box",
                        e.gate().threshold,
                        flat_ratio::HP_BOX_SIDE,
                        flat_ratio::HP_BOX_SIDE
                    ),
                }
            }
            eprintln!(
                "                  PASS is <= 1.000x against the SAME-OPERATOR baseline: \
                 regularised argmax."
            );
            eprintln!(
                "                  Fact 19's 1.253x was a DIFFERENT focus operator and does \
                 not reproduce"
            );
            eprintln!(
                "                  here; it is not this pipeline's baseline and must not be \
                 quoted as one."
            );
            eprintln!(
                "                  A plain unweighted mean measured 0.534x on the LEGACY \
                 statistic, which"
            );
            eprintln!(
                "                  is a floor and not a target, because of invariant 2. \
                 THE BASELINE FOR"
            );
            eprintln!(
                "                  THIS COLUMN HAS NOT BEEN RE-MEASURED: fact 343's 1.0739x is \
                 a RAW-sd"
            );
            eprintln!(
                "                  number and cannot be carried across to a high-pass sd. Run \
                 `strehl stack`"
            );
            eprintln!(
                "                  on the same frames and ROI for the same-operator argmax \
                 figure."
            );
        }
        None => {
            eprintln!();
            eprintln!(
                "HP RATIO        : NOT AVAILABLE -- no frame's flat ROI holds a whole {}x{} \
                 high-pass box.",
                flat_ratio::HP_BOX_SIDE,
                flat_ratio::HP_BOX_SIDE
            );
        }
    }

    // ---- the number this replaced, kept readable ---------------------------
    eprintln!();
    eprintln!("  gate    LEGACY raw sd    mean DN   LEGACY RATIO   winners in roi");
    for e in &p2.est {
        let s = flat_roi_stats(e, single, roi, geom, levels.black);
        eprintln!(
            "  {:5.2}   {:9.3}   {:11.2}   {:8.3}x   {} distinct, median {}",
            e.gate().threshold,
            s.stacked_sigma,
            s.stacked_mean,
            s.legacy_raw_ratio,
            s.distinct_winners,
            s.median_winner
        );
    }
    eprintln!(
        "                  DO NOT READ THE LEGACY COLUMN AS NOISE (facts 469/441/442/455, \
         597). It"
    );
    eprintln!("                  is a ratio of two RAW SPATIAL sds against ONE arbitrary frame.");
    eprintln!(
        "                  It is structure-dominated -- the corpus's flat reference frames are \
         50.9-80.0%"
    );
    eprintln!(
        "                  scene by variance and this ROI's own excess is printed above -- it \
         moves"
    );
    eprintln!(
        "                  over a 1.60x range with the free choice of denominator frame, and on \
         a"
    );
    eprintln!(
        "                  planted noise explosion it under-reported by 6.3x. It is printed \
         only so"
    );
    eprintln!("                  that reports written before this change stay comparable.");
    eprintln!();

    let Some(droi) = opts.detail_roi else {
        eprintln!(
            "detail ROI      : NOT REQUESTED. Invariant 1 ALONE IS NOT A RESULT -- a plain mean \
             wins it"
        );
        eprintln!(
            "                  at 0.534x while collapsing detail 58% (fact 24). Pass \
             --detail-roi X,Y,W,H."
        );
        return Ok(());
    };
    let selector = p2
        .selector
        .as_ref()
        .context("the gate-zero selector ROIs were not captured")?;
    let selector_flat_sigma: Vec<f32> = selector
        .flat
        .values
        .iter()
        .map(|v| noise.green_luma_sigma(*v))
        .collect();
    let selector_detail_sigma: Vec<f32> = selector
        .detail
        .values
        .iter()
        .map(|v| noise.green_luma_sigma(*v))
        .collect();
    let selector_controlled = cross_fitted_detail(
        GradientRoi::new(
            &selector.detail.values,
            &selector_detail_sigma,
            droi.width,
            droi.height,
        ),
        GradientRoi::new(
            &selector.flat.values,
            &selector_flat_sigma,
            roi.width,
            roi.height,
        ),
    )
    .context("building the gate-zero detail reference")?;
    let selector_metrics = detail_metrics(
        &selector.detail.values,
        &selector_detail_sigma,
        droi.width,
        droi.height,
    );
    let selector_z = selector_controlled.signal_power / selector_controlled.signal_standard_error;
    let selector_target = if detail_target_is_measurable(selector_controlled) {
        "MEASURABLE"
    } else {
        "NOT-MEASURABLE"
    };

    eprintln!("--- ACCEPTANCE INVARIANT 2 of 2: detail retention (MEASURED) ---");
    eprintln!(
        "roi             : x {} y {} w {} h {} in plane coordinates",
        droi.x, droi.y, droi.width, droi.height
    );
    eprintln!(
        "                  THIS IS A ONE-SIDED TEST. It is valid against COLLAPSE and against"
    );
    eprintln!(
        "                  nothing else. mean|grad| can be RAISED by ringing, by amplified noise"
    );
    eprintln!(
        "                  and by manufactured edges, so an INCREASE is never evidence of quality."
    );
    eprintln!(
        "                  MEASURED in the orchestrator's calibrated 1-D optics simulation (25"
    );
    eprintln!(
        "                  frames, oracle depth, latent mean|grad| 0.0392): at sigma 0.010 a Wiener"
    );
    eprintln!(
        "                  merge reads 0.0367 against selection's 0.0296 -- 24% MORE gradient --"
    );
    eprintln!(
        "                  while its gradient CORRELATION with truth is 0.7538 against 0.8595, i.e."
    );
    eprintln!(
        "                  12% LESS faithful. At sigma 0.050 argmax reads 0.0455, ABOVE the ground"
    );
    eprintln!(
        "                  truth. A mean-gradient test scores both of those as wins. It must not."
    );
    eprintln!(
        "                  MEAN |GRAD| IS ALSO CONFOUNDED BY NOISE and selection conditions that"
    );
    eprintln!(
        "                  noise on a max over N. A model sigma knows neither the max nor N."
    );
    eprintln!(
        "                  Each row therefore MEASURES its inflation on the flat ROI, separately"
    );
    eprintln!(
        "                  in the left/right halves, and applies the OPPOSITE half's scale to detail."
    );
    eprintln!(
        "                  STRUCTURE = raw / controlled-noise: pure noise reads 1.0x; real detail"
    );
    eprintln!(
        "                  reads above it. RETENTION is N/A unless the SELECTOR'S resolved detail"
    );
    eprintln!(
        "                  clears a one-sided model-derived 99% bound (alpha {:.2}). If it does,",
        DETAIL_FALSE_ANSWER_RATE
    );
    eprintln!(
        "                  retention compares resolved signal at the SAME selector noise floor,"
    );
    eprintln!(
        "                  against the full-stack gate-zero selector -- never one arbitrary frame."
    );
    eprintln!("                  The flat scale is re-measured per gate, so its N and");
    eprintln!(
        "                  admission dependence come from this run rather than a transferred bar."
    );
    eprintln!(
        "selector gate 0 : q {:+10.3} +/- {:8.3} DN^2   z {:+7.3}   target {:14}   \
         STRUCTURE {:7.3}x   raw {:9.4}   ctrl noise {:9.4}   k(L/R) {:6.3}/{:6.3}   \
         m2 {:8.4}   iso {:8.4}",
        selector_controlled.signal_power,
        selector_controlled.signal_standard_error,
        selector_z,
        selector_target,
        selector_controlled.structure,
        selector_controlled.raw_power.sqrt(),
        selector_controlled.controlled_noise_power.sqrt(),
        selector_controlled.inflation_left,
        selector_controlled.inflation_right,
        selector_metrics.m2_pooled_abs,
        selector_metrics.iso_mean
    );
    eprintln!(
        "  gate     q signal    RETENTION   VERDICT    STRUCTURE     raw rms  ctrl noise   \
         k left  k right         m2        iso"
    );
    for e in &p2.est {
        let merged_detail = roi_green_merged(e, droi, geom, levels.black);
        let detail_sig: Vec<f32> = (droi.y..droi.y + droi.height)
            .flat_map(|py| (droi.x..droi.x + droi.width).map(move |px| (px, py)))
            .map(|(px, py)| e.predicted_sigma(noise, geom.index(px, py), levels.black))
            .collect();
        let merged_flat = roi_green_merged(e, roi, geom, levels.black);
        let flat_sig: Vec<f32> = (roi.y..roi.y + roi.height)
            .flat_map(|py| (roi.x..roi.x + roi.width).map(move |px| (px, py)))
            .map(|(px, py)| e.predicted_sigma(noise, geom.index(px, py), levels.black))
            .collect();
        let controlled = cross_fitted_detail(
            GradientRoi::new(&merged_detail, &detail_sig, droi.width, droi.height),
            GradientRoi::new(&merged_flat, &flat_sig, roi.width, roi.height),
        )
        .with_context(|| format!("gate {} detail control", e.gate().threshold))?;
        let m = detail_metrics(&merged_detail, &detail_sig, droi.width, droi.height);
        let retention = equal_noise_retention(controlled, selector_controlled);
        match retention {
            DetailRetention::Measured(retention) => eprintln!(
                "  {:5.2}   {:+10.3}   {:9.3}x   {:9}   {:9.3}x   {:9.4}   {:9.4}   \
                 {:7.3}  {:7.3}   {:8.4}   {:8.4}",
                e.gate().threshold,
                controlled.signal_power,
                retention,
                detail_verdict(retention),
                controlled.structure,
                controlled.raw_power.sqrt(),
                controlled.controlled_noise_power.sqrt(),
                controlled.inflation_left,
                controlled.inflation_right,
                m.m2_pooled_abs,
                m.iso_mean
            ),
            DetailRetention::NotMeasurable => eprintln!(
                "  {:5.2}   {:+10.3}         N/A   NO TARGET   {:9.3}x   {:9.4}   {:9.4}   \
                 {:7.3}  {:7.3}   {:8.4}   {:8.4}",
                e.gate().threshold,
                controlled.signal_power,
                controlled.structure,
                controlled.raw_power.sqrt(),
                controlled.controlled_noise_power.sqrt(),
                controlled.inflation_left,
                controlled.inflation_right,
                m.m2_pooled_abs,
                m.iso_mean
            ),
        }
    }
    eprintln!(
        "                  q is SIGNED resolved gradient power. A negative q means the ROI has no"
    );
    eprintln!(
        "                  resolved detail above the cross-fitted flat control; it is not clamped"
    );
    eprintln!(
        "                  before retention. At high STRUCTURE, RETENTION approaches resolved"
    );
    eprintln!(
        "                  signal amplitude. NO TARGET is not a pass: the ratio is not identified."
    );
    eprintln!(
        "                  A rise is INVESTIGATE, not PASS: see the speckle companion below, which"
    );
    eprintln!("                  is two-sided and shares a cause with manufactured detail.");
    eprintln!();

    // The two-sided companion. mean|grad| cannot tell manufactured detail from
    // real detail; a winner-index map can, because ringing and amplified noise
    // both decorrelate the winner from its neighbours and speckle is exactly
    // that decorrelation. This is the SAME `speckle_fraction` the argmax
    // baseline is quoted against (`strehl stack`), on the merge's own
    // regularised winner, so the two numbers are directly comparable.
    let speckle = speckle_fraction(p1.stats.best_index(), geom, SPECKLE_TOLERANCE);
    eprintln!("--- COMPANION (two-sided): winner-index speckle (MEASURED) ---");
    eprintln!(
        "index speckle   : {:.3}% of pixels differ by more than {SPECKLE_TOLERANCE} from their \
         3x3 median index",
        100.0 * speckle
    );
    eprintln!(
        "                  On the REGULARISED winner, the same statistic and tolerance `strehl \
         stack`"
    );
    eprintln!(
        "                  reports for argmax. Unlike mean|grad| this is two-sided: a real scene \
         gives"
    );
    eprintln!(
        "                  smooth depth with sharp edges, and BOTH over-smoothing and \
         manufactured"
    );
    eprintln!("                  detail move it away from that.");
    eprintln!(
        "                  Fact 23's 34.4% -> 0.868% pair is BOTH the retired ring operator, \
         unregularised"
    );
    eprintln!(
        "                  then 17x17-regularised (M2-verification section 4; :205 states the \
         measure"
    );
    eprintln!(
        "                  was the ring difference, and Tenengrad did not exist until M14). \
         NEITHER is a"
    );
    eprintln!(
        "                  Tenengrad number, and no section-4 row publishes a \
         regularised-Tenengrad"
    );
    eprintln!(
        "                  speckle at all, so there is no cross-operator reference to quote \
         here. The"
    );
    eprintln!(
        "                  operator-matched figure is fact 71's 1.010% for UNREGULARISED \
         Tenengrad on"
    );
    eprintln!(
        "                  this ROI; the regularised comparable is this run's own value, above."
    );
    Ok(())
}

/// Samples pinned at the raw container maximum, and what they do to confidence.
///
/// Always reported, not hidden behind `--stats`, because a clipped pixel is a
/// correctness question rather than a diagnostic one. On a clean stack this
/// costs one comparison per sample and prints zeros — M26 measured that four of
/// six stacks in this corpus have no saturated pixels at all.
fn report_clip_census(clip: &ClipCensus) {
    let ever = clip.ever_clipped_fraction();
    let always = clip.always_clipped_fraction();
    let total = clip.geometry().pixels();
    eprintln!("--- CLIPPING CENSUS (MEASURED) ---");
    eprintln!(
        "container max   : {CONTAINER_MAX_DN} DN. NOT the usable white level (15360) -- these are"
    );
    eprintln!(
        "                  two different numbers for two different purposes and both are right:"
    );
    eprintln!("                  15360 bounds the noise model's calibrated range, 16383 is what");
    eprintln!("                  \"this sample is pinned\" means. Do not unify them.");
    eprintln!(
        "ever clipped    : {:.4}% of pixels ({} of {}) clipped in at least one frame",
        100.0 * ever,
        (ever * total as f64).round() as u64,
        total
    );
    eprintln!(
        "always clipped  : {:.4}% of pixels ({} of {}) pinned in EVERY frame",
        100.0 * always,
        (always * total as f64).round() as u64,
        total
    );
    if always > 0.0 {
        eprintln!(
            "                  ^ these carry ZERO focus information. M26 measured 616 such px on"
        );
        eprintln!(
            "                  coffee-bubbles reading cross-frame focus contrast 1.0000, the"
        );
        eprintln!(
            "                  metric's MAXIMUM, against 0.5398 median on never-clipped px --"
        );
        eprintln!(
            "                  because 85.9% of them have f_min exactly 0 (inside a uniformly"
        );
        eprintln!(
            "                  clipped blob the gradient is identically zero) while f_max is 52x"
        );
        eprintln!(
            "                  typical (the blob edge crosses them in another frame). Discipline"
        );
        eprintln!("                  29 does NOT protect against this: it preferred cross-frame");
        eprintln!("                  contrast to focus magnitude, but on a pinned pixel BOTH read");
        eprintln!("                  their maximum, so they fail in the same direction.");
    } else {
        eprintln!(
            "                  No pixel is pinned in every frame, so the maximum-severity case"
        );
        eprintln!("                  M26 measured on coffee-bubbles does not arise on this stack.");
    }
    eprintln!("                  NOTE 109MSDCF and 119MSDCF are two of the four stacks with NO");
    eprintln!("                  saturation, and 109 is also the quietest photometrically (M24).");
    eprintln!("                  A clean result on them is systematically weaker evidence than it");
    eprintln!("                  looks.");
}

/// How far a per-frame photometric gain drift moves the gate, in gate units.
///
/// # Why this exists, and what it does NOT do
///
/// There is **no per-frame gain term in this merge** (see the module note on
/// `Estimator`). M24 measured that this corpus really does drift: 0.91% peak to
/// peak on `109MSDCF`, 2.88% on `119MSDCF`, and **11.70% on `coffee-bean`**. So
/// the omission has a price, and this prints it rather than leaving it implicit.
///
/// # The conversion, and its one assumption
///
/// The focus response is `box_mean(|grad L|) / sigma(L)`, so scaling a frame's
/// signal by `g` scales the numerator by exactly `g`. In the shot-noise-limited
/// regime `sigma ~ sqrt(S)`, so the denominator scales by `sqrt(g)` and the
/// normalised response scales by **`sqrt(g)`**. A fractional level drift `d`
/// therefore moves the response by `d/2` of itself. That is DERIVED, and it is
/// an UPPER BOUND on the read-noise-dominated end, where sigma is flat in signal
/// and the response scales by the full `g` instead — in deep shadow the
/// sensitivity is twice what is printed here.
///
/// Expressed in gate units, because that is the only scale on which "does this
/// matter" has an answer: one gate unit is `sqrt(2) * FOCUS_NOISE_SD`, the SD of
/// a *difference* of two regularised responses.
fn report_photometric_sensitivity(best_focus: &[f32], noise_sd: f32) {
    let mut f: Vec<f32> = best_focus
        .iter()
        .copied()
        .filter(|v| v.is_finite())
        .collect();
    if f.is_empty() {
        return;
    }
    f.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let q = |p: f64| -> f64 { f[((p * (f.len() - 1) as f64) as usize).min(f.len() - 1)] as f64 };
    let (med, p10, p90) = (q(0.5), q(0.10), q(0.90));
    let unit = (2.0f64).sqrt() * noise_sd as f64;
    // Gate units moved per 1% of level drift: (d/2) * F / unit, with d = 0.01.
    let per_pct = |focus: f64| 0.5 * 0.01 * focus / unit;
    eprintln!("--- PHOTOMETRIC DRIFT SENSITIVITY (DERIVED from a MEASURED response) ---");
    eprintln!(
        "winner response : median {med:.4}, p10 {p10:.4}, p90 {p90:.4}  (regularised, \
         DN-normalised)"
    );
    eprintln!(
        "gate unit       : {unit:.6}  = sqrt(2) * the focus noise sd IN FORCE, the SD of a \
         difference"
    );
    eprintln!(
        "sensitivity     : {:.3} gate units per 1% of per-frame level drift (median pixel),",
        per_pct(med)
    );
    eprintln!(
        "                  {:.3} at p10 and {:.3} at p90. Shot-limited; in read-noise-",
        per_pct(p10),
        per_pct(p90)
    );
    eprintln!("                  dominated shadow it is 2x this.");
    eprintln!(
        "corpus (M24)    : 109MSDCF drifts 0.91% -> {:.2} gate units. 119MSDCF 2.88% -> {:.2}.",
        per_pct(med) * 0.91,
        per_pct(med) * 2.88
    );
    eprintln!(
        "                  coffee-bean 11.70% -> {:.2}. coffee-bubbles 8.93% -> {:.2}.",
        per_pct(med) * 11.70,
        per_pct(med) * 8.93
    );
    eprintln!("                  109MSDCF is the QUIETEST stack in the corpus and is the one most");
    eprintln!(
        "                  of this project's numbers were measured on, so a clean 109 result"
    );
    eprintln!("                  is NOT evidence that photometric variation is handled.");
    eprintln!("STATUS          : NO per-frame gain term is fitted or applied. This merge assumes");
    eprintln!(
        "                  constant photometry across the stack. The number above is the size"
    );
    eprintln!(
        "                  of that assumption, not a correction for it. Do NOT read gain from"
    );
    eprintln!("                  EXIF to fix it: M24 measured two stacks drifting 6.84% and 8.93%");
    eprintln!("                  with CONSTANT EXIF, and coffee-bean moving only 16% of what its");
    eprintln!("                  EXIF change predicts (1.0443 measured vs 1.2800). Fit it.");
}

/// One-sided reading of an equal-noise retention ratio.
///
/// **Deliberately never returns "PASS" for a value above 1.** The orchestrator
/// MEASURED (calibrated 1-D optics simulation, 25 frames, oracle depth, 2026-08)
/// that a Wiener merge can carry **24% more** mean|grad| than selection while
/// having **12% less** gradient correlation with the truth, and that at sigma
/// 0.050 argmax selection reads mean|grad| *above the ground truth's*. Every one
/// of those is a merge inventing detail, and every one of them would be scored a
/// win by a two-sided reading of this number.
///
/// This merge is a regulariser plus a noise gate, not a deconvolution, so it is
/// not itself at risk of manufacturing detail. The verdict exists so the TEST
/// cannot be gamed by a later merge that is.
fn detail_verdict(retention: f64) -> &'static str {
    if retention < DETAIL_COLLAPSE_FLOOR {
        "COLLAPSE"
    } else if retention > DETAIL_RISE_FLAG {
        "INVESTIG."
    } else {
        "ok"
    }
}

/// Equal-noise retention below this is fact 24's collapse.
///
/// The reference is now the full-stack gate-zero selector, with candidate and
/// reference compared at the same measured noise floor. At high structure,
/// 0.90 therefore means a 10% resolved-gradient amplitude loss instead of a
/// ratio to an arbitrarily defocused middle frame. The value is deliberately
/// not tuned here: it still sits well above fact 24's measured 53-58% collapse
/// and the simulated plain mean's 49-51%, but whether 10% is the right product
/// tolerance is a separate decision.
const DETAIL_COLLAPSE_FLOOR: f64 = 0.90;

/// Equal-noise retention above this is a flag to investigate, never a pass.
///
/// The selector reference has already searched the full bracket for focus. A
/// merge carrying 50% more resolved gradient than that reference is therefore
/// a reason to inspect ringing or manufactured texture, never evidence of
/// quality from this one-sided statistic.
const DETAIL_RISE_FLAG: f64 = 1.50;

// Pinned at compile time rather than in a test, because these are relationships
// between constants and a build that violates one should not link.
//
// The rise flag sits above identity so small measurement scatter is not itself
// labelled as manufactured detail.
const _: () = assert!(DETAIL_RISE_FLAG > 1.0);
// The collapse floor must sit above the -49% a plain mean produces in the
// orchestrator's simulation and the -58%/-53% fact 24 measured, or it cannot
// catch the failure it exists for.
const _: () = assert!(DETAIL_COLLAPSE_FLOOR > 0.51);
// And the band must be non-empty, or every reading is a verdict.
const _: () = assert!(DETAIL_COLLAPSE_FLOOR < DETAIL_RISE_FLAG);

/// Report the through-focus sufficient statistics, with their null.
///
/// Every channel here is reported next to the placebo that says what it would
/// read on the same frames with the focus ordering destroyed. That is the only
/// way any of these numbers means anything: the bimodality screen in particular
/// is a max-minus-min and is **large by construction** even on pure noise.
fn report_statistics(
    opts: &MergeOptions,
    p2: &Pass2,
    clip: &ClipCensus,
    geom: PlaneGeometry,
    levels: Levels,
    noise: &NoiseModel,
    perm: &[u16],
) -> Result<()> {
    let Some(tf) = p2.tf.as_ref() else {
        return Ok(());
    };
    let px = geom.pixels();
    let frames = tf.frames_folded() as usize;

    eprintln!();
    eprintln!("--- through-focus sufficient statistics (MEASURED) ---");
    eprintln!(
        "                  Gathered in PASS TWO, anchored on pass one's regularised winner, so"
    );
    eprintln!(
        "                  no third pass over the frames is needed to compute a sub-frame peak,"
    );
    eprintln!("                  a top-k list or a bimodality statistic from them.");
    eprintln!(
        "scale           : {}x{} box on the focus field (fact 152: bimodality is DEPLETED, 0.36x,",
        2 * STATS_RADIUS + 1,
        2 * STATS_RADIUS + 1
    );
    eprintln!(
        "                  at the {REGULARISER_WIDTH}x{REGULARISER_WIDTH} selection scale and only \
         appears at radius {STATS_RADIUS})"
    );
    eprintln!(
        "fine noise sd   : {FINE_FOCUS_NOISE_SD:.6}, MEASURED in-crate. The selection field's is \
         {FOCUS_NOISE_SD:.6},"
    );
    eprintln!(
        "                  but THESE TWO DO NOT DIVIDE. The fine sd is measured with NO \
         regulariser and"
    );
    eprintln!(
        "                  the selection sd with the \
         {REGULARISER_WIDTH}x{REGULARISER_WIDTH} box, so their ratio mixes a window-radius"
    );
    eprintln!(
        "                  change with the presence of a regulariser. Put both at the same \
         regularisation"
    );
    eprintln!(
        "                  and let only the operator window differ and k = 1.815 (fact 500, \
         verified"
    );
    eprintln!(
        "                  independently by M52 at 1.8145). The printed pair's ratio is 5.94 and \
         is NOT"
    );
    eprintln!(
        "                  a k: it overstates the seam by 3.27x. Both constants are correct as \
         consumed."
    );
    eprintln!(
        "memory          : {} B/px = {:.0} MB per gather, CONSTANT in the frame count.",
        ThroughFocus::bytes_per_pixel(),
        tf.allocated_bytes() as f64 / 1e6
    );
    eprintln!(
        "                  A fine focus VOLUME for these {frames} frames would be {} B/px = \
         {:.0} MB and is O(frames).",
        4 * frames,
        (px * 4 * frames) as f64 / 1e6
    );
    eprintln!(
        "                  Break-even is {} frames; the ratchet holds from there up without bound.",
        ThroughFocus::bytes_per_pixel().div_ceil(4)
    );
    eprintln!();

    // (a) sub-frame peak
    let offsets: Vec<f32> = (0..px).filter_map(|i| tf.subframe_offset(i)).collect();
    let deficits: Vec<f32> = (0..px).filter_map(|i| tf.subframe_deficit(i)).collect();
    eprintln!("(a) SUB-FRAME PEAK, by parabola on the fine triple");
    eprintln!(
        "  fitted        : {:.3}% of pixels have a complete concave triple",
        100.0 * offsets.len() as f64 / px as f64
    );
    if !offsets.is_empty() {
        let mean_abs = offsets.iter().map(|v| v.abs() as f64).sum::<f64>() / offsets.len() as f64;
        let near_half = offsets.iter().filter(|v| v.abs() > 0.4).count() as f64;
        eprintln!("  mean |offset| : {mean_abs:.4} frames");
        eprintln!(
            "  |offset|>0.4  : {:.3}% of fitted pixels are nearly half a frame from their peak",
            100.0 * near_half / offsets.len() as f64
        );
    }
    if !deficits.is_empty() {
        let mut d = deficits.clone();
        d.sort_by(|a, b| a.partial_cmp(b).unwrap());
        eprintln!(
            "  deficit (C3)  : median {:.4}, p90 {:.4}, p99 {:.4}   (log fit with baseline \
             subtraction, facts 272/304)",
            d[d.len() / 2],
            d[d.len() * 9 / 10],
            d[d.len() * 99 / 100]
        );
    }
    let disagree = (0..px).filter(|i| !tf.anchor_is_fine_argmax(*i)).count();
    let outside = (0..px).filter(|i| tf.fine_peak_outside_triple(*i)).count();
    eprintln!(
        "  scale disagree: {:.3}% of pixels have a fine argmax different from the regularised \
         winner",
        100.0 * disagree as f64 / px as f64
    );
    eprintln!(
        "  outside triple: {:.3}% have it further than {PEAK_SEPARATION} frames away -- the \
         SCREENING form",
        100.0 * outside as f64 / px as f64
    );
    eprintln!(
        "                  The first is a diagnostic and is expected to be large. The fine field \
         differs"
    );
    eprintln!(
        "                  from the selection field in TWO ways -- a smaller operator window AND \
         no"
    );
    eprintln!(
        "                  regulariser -- so its argmax moves for both reasons. At matched \
         regularisation"
    );
    eprintln!(
        "                  it is noisier by k = 1.815 (fact 500), not the 5.94 the ratio of the \
         two"
    );
    eprintln!(
        "                  published constants suggests. The second is the actionable one, \
         because"
    );
    eprintln!("                  off-by-one is still bracketed by the parabola.");
    eprintln!();

    // (b) top-k
    let full = (0..px)
        .filter(|i| tf.top_indices(*i).iter().all(|k| *k != u16::MAX))
        .count();
    let spread: Vec<f32> = (0..px)
        .map(|i| {
            let t = tf.top_values(i);
            t[0] - t[TOP_K_LAST]
        })
        .filter(|v| v.is_finite())
        .collect();
    eprintln!("(b) TOP-K, k = 4 on the fine field");
    eprintln!(
        "  complete      : {:.3}% of pixels have all four slots filled",
        100.0 * full as f64 / px as f64
    );
    if !spread.is_empty() {
        let mean = spread.iter().map(|v| *v as f64).sum::<f64>() / spread.len() as f64;
        eprintln!(
            "  top1 - top4   : mean {mean:.4} = {:.2} fine sigma",
            mean / (std::f64::consts::SQRT_2 * FINE_FOCUS_NOISE_SD as f64)
        );
    }
    eprintln!();

    // (c) bimodality, against the placebo
    let bimodal: Vec<f32> = (0..px).filter_map(|i| tf.bimodality_sigma(i)).collect();
    eprintln!("(c) BIMODALITY -- an UPPER BOUND on the prominence of a separated second peak");
    // Sort ONCE. An earlier draft passed an unsorted slice to a closure that
    // sorted a copy per call, and one of those calls was inside a per-pixel
    // loop: 8.2 million sorts of an 8.2 million element vector. It did not
    // finish. Sorting up front is the whole fix.
    let mut bimodal_sorted = bimodal.clone();
    bimodal_sorted.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let quant = |s: &[f32], q: f64| -> f32 {
        if s.is_empty() {
            return 0.0;
        }
        s[((q * (s.len() - 1) as f64) as usize).min(s.len() - 1)]
    };
    let real_mean = if bimodal.is_empty() {
        0.0
    } else {
        bimodal.iter().map(|v| *v as f64).sum::<f64>() / bimodal.len() as f64
    };
    eprintln!(
        "  real          : mean {real_mean:.3} sigma, median {:.3}, p99 {:.3}",
        quant(&bimodal_sorted, 0.5),
        quant(&bimodal_sorted, 0.99)
    );
    // Set by the placebo arm below when there is one to set it from.
    let mut bimodal_cut = if bimodal_sorted.is_empty() {
        f32::INFINITY
    } else {
        quant(&bimodal_sorted, 0.99)
    };
    let mut cut_is_circular = true;
    match p2.placebo.as_ref() {
        Some(pl) => {
            let mut fake: Vec<f32> = (0..px).filter_map(|i| pl.bimodality_sigma(i)).collect();
            let fake_mean = if fake.is_empty() {
                0.0
            } else {
                fake.iter().map(|v| *v as f64).sum::<f64>() / fake.len() as f64
            };
            fake.sort_by(|a, b| a.partial_cmp(b).unwrap());
            eprintln!(
                "  placebo       : mean {fake_mean:.3} sigma, median {:.3}, p99 {:.3}   \
                 (seeded shuffle, mean step {:.1} frames, NOT a rotation)",
                quant(&fake, 0.5),
                quant(&fake, 0.99),
                if perm.len() > 1 {
                    (0..perm.len() - 1)
                        .map(|k| perm[k].abs_diff(perm[k + 1]) as f64)
                        .sum::<f64>()
                        / (perm.len() - 1) as f64
                } else {
                    0.0
                }
            );
            eprintln!(
                "  ratio         : {:.4}x  -- BELOW 1 means the through-focus curve is genuinely",
                real_mean / fake_mean
            );
            eprintln!(
                "                  focus-ordered at this scale; AT 1 means the stack carries no"
            );
            eprintln!(
                "                  ordering information here and the screen is reading noise."
            );
            eprintln!(
                "                  The placebo reads HIGH by construction (M21: permutation is a"
            );
            eprintln!("                  null for ENRICHMENT, never for a raw rate).");
            eprintln!(
                "                  THIS RATIO IS NOT AN OCCLUSION TEST AND A READING BELOW 1 IS"
            );
            eprintln!("                  NOT EVIDENCE OF NO OCCLUSION. Occlusion enrichment is a");
            eprintln!(
                "                  CONDITIONAL quantity -- the multi-peak rate at depth steps"
            );
            eprintln!(
                "                  against the rate on smooth depth, binned on an INDEPENDENT"
            );
            eprintln!(
                "                  depth-step map. This is a GLOBAL ratio and it is saturated by"
            );
            eprintln!(
                "                  the fact that permutation manufactures multi-peakedness, so it"
            );
            eprintln!(
                "                  cannot see the effect at all. M21 measures 4.38x on coffee-bean"
            );
            eprintln!(
                "                  conditioned properly, against a null of 1.01x, where this"
            );
            eprintln!(
                "                  global ratio reads 0.86x. Both are correct; only one is an"
            );
            eprintln!(
                "                  answer to the occlusion question. The per-pixel statistic"
            );
            eprintln!(
                "                  supports the conditional test; this summary line does not."
            );
            // The cut for the C4 bimodality flag. Taken from the PLACEBO's p99,
            // never from the real distribution's own p99: the latter flags
            // exactly 1% of pixels by construction and reports the definition
            // of the quantile back as if it were a measurement. An earlier draft
            // did that and printed 82417 px -- 1.0000% -- on both stacks.
            //
            // Against the null's p99, the flagged fraction is a real number: a
            // reading BELOW 1% means the real curve has FEWER prominent far
            // peaks than chance, which is what a focus-ordered stack should do.
            bimodal_cut = quant(&fake, 0.99);
            cut_is_circular = false;
        }
        None => eprintln!(
            "  placebo       : NOT MEASURED. Pass --stats-placebo. Without it the number above \
             is uninterpretable."
        ),
    }
    eprintln!();

    // Confidence vector.
    let est = &p2.est[0];
    let vectors: Vec<ConfidenceVector> = (0..px)
        .map(|i| {
            tf.confidence(
                est.n_eff()[i],
                est.green_mean(i) - levels.black,
                noise,
                i,
                bimodal_cut,
            )
        })
        .collect();
    let (mask, b) = do_not_trust_mask(&vectors, opts.confidence_tail);
    let clip_union = (0..px.min(vectors.len()))
        .filter(|&i| mask[i] || clip.always_clipped(i))
        .count();
    let clip_only = (0..px.min(vectors.len()))
        .filter(|&i| !mask[i] && clip.always_clipped(i))
        .count();
    eprintln!(
        "(d) CONFIDENCE VECTOR at gate {:.2} -- four channels, NOT a score",
        est.gate().threshold
    );
    eprintln!(
        "                  Facts 280-282: C1 is ANTI-correlated with C3's target (0.89x lift), so"
    );
    eprintln!(
        "                  no monotone scalar summary is faithful. The honest answer is the UNION."
    );
    eprintln!(
        "  C1 sigma      : worst {:.1}% at >= {:.3} DN -> {} px",
        100.0 * opts.confidence_tail,
        b.sigma_cut,
        b.by_sigma
    );
    eprintln!(
        "  C2 perplexity : worst {:.1}% at >= {:.3} -> {} px",
        100.0 * opts.confidence_tail,
        b.perplexity_cut,
        b.by_perplexity
    );
    eprintln!(
        "  C3 deficit    : worst {:.1}% at >= {:.4} -> {} px",
        100.0 * opts.confidence_tail,
        b.deficit_cut,
        b.by_deficit
    );
    let flag_count = |f: u8| vectors.iter().filter(|v| v.has(f)).count();
    eprintln!(
        "  C4 flags      : {} px  (boundary {}, bimodal {}, peak outside triple {})",
        b.by_flags,
        flag_count(FLAG_BRACKET_BOUNDARY),
        flag_count(FLAG_BIMODAL),
        flag_count(FLAG_SCALE_DISAGREEMENT)
    );
    eprintln!(
        "                  bimodal cut {bimodal_cut:.3} sigma, from the {}. {:.4}% of pixels \
         clear it;",
        if cut_is_circular {
            "REAL distribution's own p99 -- CIRCULAR, it flags 1% by definition"
        } else {
            "PLACEBO's p99"
        },
        100.0 * flag_count(FLAG_BIMODAL) as f64 / px as f64
    );
    eprintln!(
        "                  1% is the no-effect reading, below 1% means FEWER prominent far peaks"
    );
    eprintln!("                  than chance -- which is what a focus-ordered stack should give.");
    eprintln!(
        "  UNION         : {:.3}% of pixels ({} of {})   -- M34 measured 14.278% at a 5% tail",
        100.0 * b.union as f64 / b.total as f64,
        b.union,
        b.total
    );
    let always_n = (0..px.min(vectors.len()))
        .filter(|&i| clip.always_clipped(i))
        .count();
    eprintln!(
        "  C5 clipped    : {always_n} px pinned in EVERY frame carry no focus information at all."
    );
    eprintln!(
        "                  {clip_only} of them are NOT caught by C1-C4, because a pinned pixel"
    );
    eprintln!(
        "                  reads the confidence metric's MAXIMUM rather than its minimum (M26)."
    );
    eprintln!(
        "  UNION + C5    : {:.3}% of pixels ({} of {})   -- the mask a consumer should use",
        100.0 * clip_union as f64 / b.total as f64,
        clip_union,
        b.total
    );
    // The scale-disagreement channel is new here, so report the union without it
    // too. Comparing a four-channel union against M34's three-channel one and
    // calling the difference a finding would be a reporting defect.
    let m34_like: Vec<ConfidenceVector> = vectors
        .iter()
        .map(|v| {
            let mut c = *v;
            c.flags &= !FLAG_SCALE_DISAGREEMENT;
            c
        })
        .collect();
    let (_, b3) = do_not_trust_mask(&m34_like, opts.confidence_tail);
    eprintln!(
        "  UNION w/o C4' : {:.3}% ({} px) with the NEW scale-disagreement flag removed -- this is",
        100.0 * b3.union as f64 / b3.total as f64,
        b3.union
    );
    eprintln!(
        "                  the channel set M34's 14.278% was measured over, and the only one \
         comparable."
    );
    let mean_pp = (0..px)
        .map(|i| tf.posterior_perplexity(i) as f64)
        .sum::<f64>()
        / px as f64;
    eprintln!(
        "  mean C2       : {mean_pp:.4} against mean n_eff {:.4} at this gate -- the soft and hard",
        est.mean_n_eff()
    );
    eprintln!(
        "                  readings of the same acceptance set, on the same calibrated scale."
    );
    Ok(())
}

/// Index of the last top-k slot. Named so the report cannot silently drift from
/// `strehl_core::through_focus::TOP_K`.
const TOP_K_LAST: usize = strehl_core::through_focus::TOP_K - 1;

/// Seed for the placebo frame permutation. Fixed so a placebo reading is
/// reproducible from the command line alone.
const PLACEBO_SEED: u64 = 0x4D31_385E;

#[cfg(test)]
#[allow(clippy::too_many_arguments)]
fn write_merged(
    merged: Merged<'_>,
    levels: Levels,
    wb: Option<[f32; 3]>,
    xyz_to_cam: Option<&([[f32; 3]; 3], String)>,
    space: image_out::OutputSpace,
    demosaic: bool,
    exposure: Exposure,
    restore: Option<strehl_core::restore::RestorePlan<'_>>,
    path: &Path,
) -> Result<()> {
    write_merged_observed(
        merged, levels, wb, xyz_to_cam, space, demosaic, exposure, restore, path, None, None, None,
    )
}

#[allow(clippy::too_many_arguments)]
fn write_merged_observed(
    merged: Merged<'_>,
    levels: Levels,
    wb: Option<[f32; 3]>,
    xyz_to_cam: Option<&([[f32; 3]; 3], String)>,
    space: image_out::OutputSpace,
    demosaic: bool,
    exposure: Exposure,
    restore: Option<strehl_core::restore::RestorePlan<'_>>,
    path: &Path,
    progress: Option<&crate::ui_progress::Progress>,
    linear_master: Option<&Path>,
    baked_recipe: Option<&strehl_edit::DevelopmentRecipe>,
) -> Result<()> {
    write_merged_observed_with_coverage(merged,levels,wb,xyz_to_cam,space,demosaic,
        exposure,restore,path,progress,linear_master,baked_recipe,None)
}

/// Optional union-canvas writer. The ordinary wrapper supplies no mask.
#[allow(clippy::too_many_arguments)]
fn write_merged_observed_with_coverage(
    merged: Merged<'_>, levels: Levels, wb: Option<[f32;3]>,
    xyz_to_cam: Option<&([[f32;3];3],String)>, space: image_out::OutputSpace,
    demosaic: bool, exposure: Exposure, restore: Option<strehl_core::restore::RestorePlan<'_>>,
    path: &Path, progress: Option<&crate::ui_progress::Progress>, linear_master: Option<&Path>,
    baked_recipe: Option<&strehl_edit::DevelopmentRecipe>, coverage: Option<&[bool]>,
) -> Result<()> {
    write_merged_observed_with_reconstruction(merged,levels,wb,xyz_to_cam,space,demosaic,
        exposure,restore,path,progress,linear_master,baked_recipe,coverage,None)
}

#[cfg(test)]
#[path = "session-reconstruction-writer-tests.rs"]
mod session_reconstruction_writer_tests;

/// The optional callback runs after the existing native WB/MHC calculation and
/// before color/highlight/tone development. Ordinary callers supply None.
#[allow(clippy::too_many_arguments)]
fn write_merged_observed_with_reconstruction(
    merged: Merged<'_>, levels: Levels, wb: Option<[f32;3]>,
    xyz_to_cam: Option<&([[f32;3];3],String)>, space: image_out::OutputSpace,
    demosaic: bool, exposure: Exposure, restore: Option<strehl_core::restore::RestorePlan<'_>>,
    path: &Path, progress: Option<&crate::ui_progress::Progress>, linear_master: Option<&Path>,
    baked_recipe: Option<&strehl_edit::DevelopmentRecipe>, coverage: Option<&[bool]>,
    reconstruction: Option<image_out::session_reconstruction_output::NativeReconstruction<'_>>,
) -> Result<()> {
    ensure!(reconstruction.is_none() || (demosaic && restore.is_none() && coverage.is_none()),
        "original-CFA reconstruction requires native-size, single-view output without restoration");
    if let Some(mask)=coverage {
        ensure!(demosaic && restore.is_none() && mask.len()==merged.geometry().pixels()
            && mask.iter().any(|&v|v),"union output needs supported full-resolution samples and no restoration");
    }
    if let Some(progress) = progress {
        progress.render_step("develop", "started");
    }
    // The transfer curve, and *only* the transfer curve. Bound here so the
    // byte-frozen arithmetic further down stays textually identical to what
    // M85 proved: it reads `srgb` exactly as it always did, and the meaning of
    // that name has not changed -- what changed is that the matrix no longer
    // rides on it.
    let srgb = space.applies_curve();
    // Crop has already happened while preparing each frame. The collapsed
    // planes are compact and every downstream consumer addresses them
    // directly; applying `domain.rect` here would crop a second time and would
    // also rebase a transform that was intentionally evaluated in full-plane
    // coordinates.
    let geom = merged.geometry();
    if let Merged::Bands { domain, .. } = &merged
        && image_out::tone_subject::active()
    {
        // The subject is outlined on the whole active area.
        image_out::tone_subject::set_crop(
            (domain.full.width, domain.full.height),
            (
                domain.rect.x,
                domain.rect.y,
                domain.rect.width,
                domain.rect.height,
            ),
        );
    }
    if let Merged::Bands { domain, .. } = &merged
        && domain.is_cropped()
    {
        eprintln!(
            "output domain    : compact Crop {}x{} from full-plane origin ({}, {}); \
             collapsed plane written directly (no second crop)",
            geom.width, geom.height, domain.rect.x, domain.rect.y
        );
    }
    let n = geom.pixels();
    let range = levels.range();
    ensure!(range > 0.0, "white level is not above black level");
    let black = levels.black;
    // The only place the halo correction can reach, and the only place the two
    // backends' conventions are reconciled. Both return BLACK-SUBTRACTED,
    // non-negative DN, so every `norm` below is one multiply and neither arm's
    // convention leaks into it. For the estimator that is `(raw - black).max(0)`
    // computed here instead of three lines later -- the same operations in the
    // same order, which is what keeps the measurement branch byte-frozen.
    // Untreated pixels fall straight through to the estimator, so `halo = None`
    // and "treated nothing" produce the identical file.
    let val = |p: CfaPlane, i: usize| merged.value(p, i, black);
    let gmean = |i: usize| merged.green_mean(i, black);
    let gains = wb.unwrap_or([1.0, 1.0, 1.0]);

    // The colour matrix rides with `--srgb`, and only with `--srgb`. Both are
    // rendering decisions -- "for looking at, NOT for measuring" -- and keeping
    // them on one switch is what leaves the default linear path byte-frozen for
    // the corpus (M85). Without a characterisation there is no matrix and the
    // output stays camera-native, which the report line below says out loud.
    // The colour matrix rides with **either** colorimetric space, and the
    // transfer curve rides only with `--srgb`. Those were one switch until
    // `OutputSpace` broke the weld, and the weld was why there was no way to
    // ask for the one mode measurement actually needs: stated primaries,
    // still linear. Without a characterisation there is no matrix and the
    // output stays camera-native, which the report line below says out loud.
    let matrix = if space.wants_matrix() {
        xyz_to_cam.and_then(|(m, _)| strehl_core::color::camera_to_srgb(*m))
    } else {
        None
    };
    if space.wants_matrix() {
        match (matrix, xyz_to_cam) {
            (Some(_), Some((m, src))) => {
                let neutral = strehl_core::color::neutral_response(*m);
                eprintln!(
                    "colour          : camera RGB -> {} (BT.709 primaries, D65 white)",
                    if space.applies_curve() {
                        "sRGB"
                    } else {
                        "LINEAR sRGB"
                    }
                );
                eprintln!("                  characterisation: {src}");
                eprintln!(
                    "                  XYZ->cam rows: [{:.4} {:.4} {:.4}] [{:.4} {:.4} {:.4}] [{:.4} {:.4} {:.4}]",
                    m[0][0], m[0][1], m[0][2], m[1][0], m[1][1], m[1][2], m[2][0], m[2][1], m[2][2]
                );
                eprintln!(
                    "                  implied daylight WB R {:.4} B {:.4}, against as-shot R {:.4} B {:.4}",
                    neutral[1] / neutral[0],
                    neutral[1] / neutral[2],
                    gains[0],
                    gains[2]
                );
                eprintln!(
                    "                  Order: black, as-shot WB, {}, matrix, clamp{}.",
                    if demosaic { "demosaic" } else { "2x2 bin" },
                    if space.applies_curve() {
                        ", sRGB curve"
                    } else {
                        " -- NO transfer curve, safe to measure on"
                    }
                );
            }
            _ => {
                eprintln!(
                    "colour          : no usable camera characterisation; emitting CAMERA-NATIVE RGB."
                );
                eprintln!(
                    "                  Expect a colour cast. This is not a render of what the sensor saw."
                );
            }
        }
    }

    // ---- exposure ---------------------------------------------------------
    //
    // The statistic is ALWAYS taken on the binned quad grid, even under
    // --demosaic. The demosaic is an interpolation and must not be able to
    // move the exposure, and MEASURED (docs/research/M100-exposure.md 3) it
    // does not want to: the binned and demosaiced grids of the same stack put
    // the luminance percentile at 0.322559 and 0.322549, the same answer to
    // 1/100 stop. Computing it here is also 4x cheaper and needs no second
    // full-resolution buffer.
    //
    // It reads through `val`/`gmean`, so with the halo correction on it
    // measures the pixels it is about to write, not a different image.
    let choose = || {
        let norm = |v: f32, gain: f32| v * gain / range;
        let mut luma: Vec<f32> = (0..n)
            .filter(|&i|coverage.is_none_or(|mask|mask[i]))
            .map(|i| {
                color::display_luminance(
                    [
                        norm(val(CfaPlane::R, i), gains[0]),
                        norm(gmean(i), gains[1]),
                        norm(val(CfaPlane::B, i), gains[2]),
                    ],
                    matrix.as_ref(),
                )
            })
            .collect();
        color::choose_exposure(&mut luma)
    };
    let applied = match exposure {
        Exposure::None => AppliedExposure::IDENTITY,
        Exposure::Stops(stops) => AppliedExposure {
            stops,
            automatic: false,
        },
        Exposure::Auto => choose().unwrap_or_else(|| {
            eprintln!(
                "exposure        : --auto-exposure found no positive luminance; leaving it alone."
            );
            AppliedExposure::IDENTITY
        }),
    };
    // M100/M109 REGRESSION GUARD, ported from the identical argument already
    // written out in `stack.rs`. THE TONE STAGE SUPERSEDES `--auto-exposure` on
    // the `--srgb` path, so the gain is computed, reported and NOT applied.
    // This is a declared no-op, not a silent one.
    //
    // The two are the SAME RULE written twice: `color::AUTO_EXPOSURE_PERCENTILE`
    // is 99.9 and `image_out::TONE_WHITE_PCT` is 99.9;
    // `color::AUTO_EXPOSURE_TARGET` is 0.90 and `image_out::TONE_WHITE_TARGET`
    // is 0.90. `stack.rs` carries the full derivation. This path -- the one the
    // `stack` subcommand actually runs -- was simply never given the same guard,
    // so the tone stage landed here without it.
    //
    // MEASURED on `stack D:\personal\macro\109MSDCF --srgb`, 22 frames:
    //   with    --auto-exposure : 92.03% of pixels clipped at 65535, median 65535
    //   without --auto-exposure :  0.00% clipped,                    median 61063
    // and the acceptance pin 9b05d0b7, which predates the tone stage, renders
    // the same recipe at 0.00% clipped / median 60918. The pin's auto-exposure
    // and HEAD's tone stage therefore land in the SAME place, and applying both
    // multiplies an already-normalised image by its own chosen gain a second
    // time. Across the corpus that blew 11 of 18 masters to a white median.
    //
    // Without `--srgb` there is no tone placement, so the flag stays
    // load-bearing there; that is the one case this guard must not steal.
    let superseded = (srgb && applied.automatic).then_some(applied);
    let applied = if superseded.is_some() {
        AppliedExposure::IDENTITY
    } else {
        applied
    };
    if let Some(auto) = superseded {
        eprintln!("exposure        : --auto-exposure is SUPERSEDED and applies NOTHING.");
        eprintln!(
            "                  It would have chosen {auto}, but --srgb's tone rendering\n\
             \x20                 already places luminance p{} at {:.2} -- the identical rule.\n\
             \x20                 Applying both double-normalises and blows the highlights\n\
             \x20                 (measured: 92% of pixels clipped). This render is\n\
             \x20                 byte-for-byte a plain --srgb render.",
            color::AUTO_EXPOSURE_PERCENTILE,
            color::AUTO_EXPOSURE_TARGET
        );
        eprintln!("                  To deviate deliberately from that rendering, use --exposure.");
    }
    if !applied.is_identity() || applied.automatic {
        eprintln!(
            "exposure        : {applied}, {}",
            if applied.automatic {
                "chosen from the image"
            } else {
                "as asked"
            }
        );
        if applied.automatic {
            eprintln!(
                "                  rule: linear-sRGB luma p{} -> {:.2} on the binned grid (M100).",
                color::AUTO_EXPOSURE_PERCENTILE,
                color::AUTO_EXPOSURE_TARGET
            );
            eprintln!(
                "                  reproduce this exact file with {}",
                applied.reproduce_flag()
            );
        }
        eprintln!(
            "                  ONE multiply in linear light, before the curve. No tone curve, no"
        );
        eprintln!("                  saturation, no roll-off: every unclipped ratio is unchanged.");
    } else if srgb && superseded.is_none() {
        // ADVISORY ONLY. Nothing is applied and no byte moves; this exists so
        // that "--srgb looks grey" is answered by the tool rather than by a
        // bug report. M100 recommends against making --auto-exposure the
        // default precisely because a silent, scene-dependent gain makes two
        // renders incomparable -- so the number is offered, not taken.
        if let Some(would) = choose()
            && would.stops.abs() >= 0.05
        {
            eprintln!(
                "exposure        : none -- this is a FAITHFUL render of the capture, which is \
                 not the same",
            );
            eprintln!(
                "                  thing as a flattering one. --auto-exposure would choose {}.",
                would
            );
            eprintln!(
                "                  Nothing was applied. Pass {} to apply it. (--auto-exposure is\n\
                 \x20                 superseded by the tone rendering on this path and applies\n\
                 \x20                 nothing -- see the M100/M109 guard above.)",
                would.reproduce_flag()
            );
        }
    }

    // M109: the matrix must not be handed a triple in which one channel is
    // pinned at the container maximum while white balance has carried the
    // others past it -- that is what renders blown neutral white magenta.
    // See `docs/research/M109-highlights.md`. `with_saturation` additionally
    // states where usable white sits, which is what the chroma roll-off in
    // `strehl_core::highlight` needs; see `docs/research/BUILD-HIGHLIGHT.md`.
    // `.with_exposure_gain` is what carries the commanded exposure past the
    // tone normalisation. Without it the gain folded into `norm` below is
    // divided straight back out by `--srgb`'s auto-tone, because both tone
    // anchors are linear in the data (measured: a commanded 64x span
    // delivered 1.0000000, bit-identical across 98,898,048 samples).
    // See `Develop::exposure_gain` and docs/research/BUILD-DEFECT.md S14.
    // Plan X4: a fused stack's ceiling is where its highlight groups pin.
    let headroom = crate::highlight_fusion::ceiling_factor();
    // Fix round 2: tone's pinned test may step past a base that clips the
    // body to the next exposure's ceiling (`tone_subject::Pins`).
    image_out::tone_subject::set_fused_ceilings(crate::highlight_fusion::fused_ceilings());
    let dev = space
        .develop(matrix.map(|r| {
            let r = r.with_saturation(levels, gains, applied.gain());
            match headroom {
                Some(f) => r.with_fused_headroom(f),
                None => r,
            }
        }))
        .with_exposure_gain(applied.gain());

    if demosaic {
        // Full resolution. The merge already estimates all four CFA sites of
        // every quad independently -- `Estimator` carries four accumulators and
        // reuses one focus decision across them -- so this is pure interleaving
        // of data that was already there, not an inference. Nothing about the
        // gate, the fold or the election changes.
        let (mw, mh) = (geom.width * 2, geom.height * 2);
        let mut mosaic = vec![0.0f32; mw * mh];
        // Normalised but deliberately NOT clamped above: the demosaic and the
        // matrix both need the headroom, and the clamp happens once, after the
        // matrix, in `image_out`. The exposure gain rides in the same multiply
        // -- see the binned branch below for why that is exact and not merely
        // convenient.
        let eg = applied.gain();
        let norm = |v: f32, gain: f32| v * gain * eg / range;
        // The four CFA planes, materialised BEFORE interleaving so that the
        // restoration runs on the grid the gather actually resampled: one
        // sample per quad per plane. Restoring after the interleave would hand
        // the filter a mosaic, in which neighbouring samples are different
        // colours, and the correction would be nonsense.
        //
        // With `restore` None each value is the same expression, evaluated in
        // the same order, as before this branch was wired.
        let spec = [
            (CfaPlane::R, gains[0]),
            (CfaPlane::G1, gains[1]),
            (CfaPlane::G2, gains[1]),
            (CfaPlane::B, gains[2]),
        ];
        let mut planes: Vec<Vec<f32>> = Vec::with_capacity(4);
        for (p, gain) in spec {
            let mut v: Vec<f32> = (0..n).map(|i| norm(val(p, i), gain)).collect();
            if let Some(plan) = restore.as_ref() {
                // The plane's own mean, black-subtracted, is where the
                // calibrated model is evaluated -- shot noise is signal
                // dependent, so a single global level would misprice three of
                // the four planes.
                let mean_dn = if n == 0 {
                    0.0
                } else {
                    ((0..n).map(|i| val(p, i) as f64).sum::<f64>() / n as f64) as f32
                };
                let scale = (gain * eg / range) as f64;
                let cfg = plan.config(plan.sigma2(p, mean_dn, scale));
                let rep =
                    strehl_core::restore::restore_plane(&mut v, geom.width, geom.height, &cfg);
                // `max_gain` is the ONE-dimensional response, and this report
                // used to stop there. `restore_plane` convolves x and then y
                // with the same taps, so the picture receives `G(fx) * G(fy)`
                // and on the diagonal that is the square -- a filter reported
                // at 1.43 delivers 2.05, and a `gain_cap` of 1.7 delivers 2.89.
                // Both numbers are printed because the cap is expressed in the
                // 1-D units the caller sets and the pixels are in the other.
                //
                // sigma^2 is reported in DN^2, NOT in the normalised units the
                // filter runs in. Those units carry `scale^2` ~ 2.3e-10, so the
                // working value prints as 0.0 at any sane precision and says
                // nothing. DN^2 is also the unit every other noise number in
                // this project is quoted in, so it is the one that can be
                // compared against the calibration. The ratio sigma^2/S is
                // scale-invariant, so this is a change of display only.
                //
                // It is printed at all because it, not `cap`, decides the
                // strength: the cap is measured never to bind (see the module
                // header), so a log showing only the cap shows only the guard
                // that did not fire.
                eprintln!(
                    "restore {p:?}       : cap {:.3}, max gain {:.4} (2-D {:.4}), at Nyquist \
                     {:.4}, recovered {:.4}, mean {mean_dn:.1} DN, sigma2 {:.1} DN^2",
                    cfg.gain_cap,
                    rep.max_gain,
                    rep.max_gain * rep.max_gain,
                    rep.gain_at_nyquist,
                    rep.recovered_fraction,
                    plan.sigma2(p, mean_dn, 1.0)
                );
                // The cost column. A sharpening number without this beside it
                // is exactly the evidence this project does not accept: the
                // whole risk of a Wiener restoration is overshoot at an edge,
                // and overshoot at a silhouette is the halo the pyramid merge
                // was built to remove. `worst` is converted back to DN so it
                // can be read against the step it sits on.
                eprintln!(
                    "                  overshoot {:.4}% of px outside their own support, \
                     worst {:.1} DN",
                    rep.outside_support * 100.0,
                    if scale > 0.0 {
                        rep.worst_excursion / scale
                    } else {
                        rep.worst_excursion
                    }
                );
            }
            planes.push(v);
        }
        for py in 0..geom.height {
            let (top, bot) = mosaic[py * 2 * mw..].split_at_mut(mw);
            for px in 0..geom.width {
                let i = py * geom.width + px;
                // RGGB, matching `CfaPlane::rggb_at`: R G1 on the even row,
                // G2 B on the odd one.
                top[px * 2] = planes[0][i];
                top[px * 2 + 1] = planes[1][i];
                bot[px * 2] = planes[2][i];
                bot[px * 2 + 1] = planes[3][i];
            }
        }
        if ca_refine::preview_active() {
            // A lateral-CA preview pass: measure what the correction leaves on
            // the white-balanced mosaic -- before any demosaic borrows one
            // channel's detail for another, or a colour matrix mixes them --
            // and write nothing. Under windows-first (lane gate-windows), on
            // the full-resolution colour of the carried planes instead, the
            // colour the master is built from.
            let how = ca_refine::preview_measure()?;
            match &merged {
                Merged::Bands { planes: raw, .. }
                    if raw.len() == colour_carry::PLANES
                        && how != ca_refine::PreviewMeasure::Mosaic =>
                {
                    let mut all = planes;
                    for (p, plane) in raw.iter().enumerate().skip(BAND_PLANES) {
                        let gain = gains[colour_carry::plane_channel(p)];
                        all.push(plane.iter().map(|v| norm(v.max(0.0), gain)).collect());
                    }
                    let rgb = colour_carry::interleave(&all, geom.width, geom.height);
                    ca_refine::capture_rgb(mw, mh, &rgb, how);
                }
                _ => ca_refine::capture(mw, mh, &mosaic),
            }
            return Ok(());
        }
        // `STREHL_CARRY_RGB` and `STREHL_OPTICAL_RESTORE`: full-resolution
        // linear RGB, then the write. Without the carry it is the Malvar
        // demosaic of the same mosaic the default branch below writes.
        let carried = match &merged {
            Merged::Bands { planes: raw, .. } if raw.len() == colour_carry::PLANES => Some(*raw),
            _ => None,
        };
        let restoring = optical_restore::active();
        if carried.is_some() || restoring {
            ensure!(
                reconstruction.is_none() && coverage.is_none() && restore.is_none(),
                "{} and {} write one full-resolution view, without the gather-kernel restoration",
                colour_carry::ENV,
                optical_restore::ENV
            );
            let mut rgb = match carried {
                Some(raw) => {
                    let mut all = planes;
                    for (p, plane) in raw.iter().enumerate().skip(BAND_PLANES) {
                        let gain = gains[colour_carry::plane_channel(p)];
                        all.push(plane.iter().map(|v| norm(v.max(0.0), gain)).collect());
                    }
                    colour_carry::interleave(&all, geom.width, geom.height)
                }
                None => {
                    drop(planes);
                    let m = strehl_core::demosaic::Mosaic {
                        data: &mosaic,
                        width: mw,
                        height: mh,
                    };
                    let mut rgb = vec![0f32; mw * mh * 3];
                    rgb.par_chunks_mut(mw * 3)
                        .enumerate()
                        .for_each(|(y, row)| strehl_core::demosaic::demosaic_row(&m, y, row));
                    rgb
                }
            };
            drop(mosaic);
            let mut restored_ok = false;
            let mut chroma_filtered = false;
            // `STREHL_GLINT_LAYER`: the glints from their own focus, as the
            // picture with the layer's target blended in over the rows its
            // mask touches. Restored with the picture (the default), it is
            // made here and filtered beside it; otherwise after every filter.
            let glint_norm =
                |p: usize, v: f32| norm(v.max(0.0), gains[colour_carry::plane_channel(p)]);
            let mut layered = match (carried, glint_layer::pending()) {
                (Some(raw), Some(true)) if restoring => glint_layer::layered(
                    &rgb,
                    geom.width,
                    geom.height,
                    raw,
                    range,
                    glint_norm,
                    true,
                )?,
                _ => None,
            };
            if restoring {
                let Merged::Bands { planes: raw, .. } = &merged else {
                    anyhow::bail!("{} needs the pyramid merge", optical_restore::ENV);
                };
                let restored = optical_restore::restore(
                    &mut rgb,
                    mw,
                    mh,
                    raw,
                    optical_restore::Norm {
                        gains,
                        exposure: eg,
                        range,
                        pin: f32::from(strehl_core::clip::CONTAINER_MAX_DN) - black,
                    },
                    layered.as_mut().map(|l| l.extra()),
                );
                // Defaulted, a stack the restoration cannot measure is
                // written unrestored; asked for, it is an error. The image is
                // untouched until every measurement has succeeded.
                if let Some(l) = layered.as_mut() {
                    glint_layer::carry_cores(l);
                }
                match restored {
                    Ok(chroma) => {
                        restored_ok = true;
                        chroma_filtered = chroma;
                    }
                    Err(e) if optical_restore::defaulted() => optical_restore::not_applied(&e),
                    Err(e) => return Err(e),
                }
            }
            // The per-stack check of lateral colour by component, on the
            // channels as merged (and restored), before any smoothing ties
            // red and blue to green.
            if carried.is_some() && colour_components::mode()? != colour_components::Mode::Off {
                colour_components::report_residuals(&rgb, mw, mh);
            }
            // After the restoration, which works on each channel as measured:
            // smoothing first would hand red and blue green's fine detail.
            // `STREHL_CHROMA_FILTER=measured` replaced it inside the
            // restoration; when that could not run, the smoothing stands.
            if carried.is_some() && !chroma_filtered {
                if optical_restore::chroma_measured()? {
                    eprintln!(
                        "chroma filter   : {}=measured asked for, but the restoration did not \
                         run on this render; the 1 px smoothing is applied instead",
                        optical_restore::CHROMA_ENV
                    );
                }
                colour_carry::smooth_chroma(&mut rgb, mw, mh);
                if let Some(l) = layered.as_mut() {
                    let t = Instant::now();
                    glint_layer::smooth_chroma(l, mw);
                    glint_layer::trace("its chroma smoothing", t);
                }
            }
            // The layer where its mask is positive, after every filter, so
            // the samples outside it keep their bits.
            if let Some(raw) = carried {
                if layered.is_none() {
                    layered = glint_layer::layered(
                        &rgb,
                        geom.width,
                        geom.height,
                        raw,
                        range,
                        glint_norm,
                        false,
                    )?;
                }
                if let Some(l) = layered.as_mut() {
                    let t = Instant::now();
                    glint_layer::blend(&mut rgb, mw, l);
                    glint_layer::trace("blended", t);
                }
            }
            if let Some(progress) = progress {
                progress.render_step("develop", "finished");
                progress.render_step("write", "started");
            }
            // The development is measured on the picture without the layer,
            // so that the photograph outside the mask keeps its bits too.
            let picture = &rgb;
            let unlayered = layered
                .as_ref()
                .map(|l| move |i: usize| l.unlayered(picture, mw, i));
            let t_write = Instant::now();
            image_out::write_rgb_full(
                path,
                mw,
                mh,
                &rgb,
                &dev,
                linear_master,
                baked_recipe,
                unlayered
                    .as_ref()
                    .map(|f| f as &(dyn Fn(usize) -> [f32; 3] + Sync)),
            )?;
            glint_layer::trace("the write (with or without the layer)", t_write);
            if let Some(progress) = progress {
                progress.render_step("write", "finished");
            }
            eprintln!();
            eprintln!(
                "wrote           : {} ({mw} x {mh}, 16-bit RGB, {}, {}{})",
                path.display(),
                dev.caveat(),
                if carried.is_some() {
                    "colour carried through the merge, no demosaic"
                } else {
                    "Malvar-He-Cutler demosaic"
                },
                if restored_ok {
                    ", optically restored"
                } else {
                    ""
                }
            );
            return Ok(());
        }
        if let Some(progress) = progress {
            progress.render_step("develop", "finished");
            progress.render_step("write", "started");
        }
        if let Some(reconstruction) = reconstruction {
            use image_out::session_reconstruction_output::{NativeNormalization,prepare_native_camera_image,write_reconstructed_camera_image};
            let mut image = prepare_native_camera_image(mw,mh,&mosaic,&dev,reconstruction.output_memory_budget)?;
            (reconstruction.transform)(&mut image,NativeNormalization {
                white_balance:gains,exposure_gain:eg,range,
            })?;
            write_reconstructed_camera_image(path,image,linear_master,baked_recipe)?;
        } else {
        image_out::write_demosaiced_with_master_coverage(
            path,
            mw,
            mh,
            &mosaic,
            &dev,
            linear_master,
            baked_recipe,
            coverage,
        )?;
        }
        if let Some(progress) = progress {
            progress.render_step("write", "finished");
        }
        eprintln!();
        eprintln!(
            "wrote           : {} ({mw} x {mh}, 16-bit RGB, {}, Malvar-He-Cutler demosaic)",
            path.display(),
            dev.caveat()
        );
        eprintln!("                  Full sensor resolution: every CFA site estimated, one focus");
        eprintln!(
            "                  decision per quad. Interpolated -- do not measure resolution on it."
        );
        return Ok(());
    }

    if matrix.is_some() || !applied.is_identity() {
        // Binned, with colour and/or exposure. Same 2x2 binning as below; the
        // matrix and the gain are the only differences, and the values are left
        // unclamped until after both.
        //
        // **The exposure rides in the normalisation multiply, and that is exact
        // rather than convenient.** The colour matrix and the demosaic are both
        // LINEAR operators, so `M(g*v) = g*M(v)`: multiplying here and
        // multiplying between the matrix and the clamp are the same transform
        // (`strehl_core::color::tests::the_gain_commutes_with_the_colour_matrix`).
        // What is *not* free is that it must land before the clamp, so a
        // negative exposure can pull a value back down from above 1.0 instead
        // of scaling one already flattened to it. Folding it here is also what
        // lets the byte-frozen branch below stay textually untouched.
        let eg = applied.gain();
        let norm = |v: f32, gain: f32| v * gain * eg / range;
        let mut lin = vec![0.0f32; n * 3];
        let (pixels, _) = lin.as_chunks_mut::<3>();
        for (i, px) in pixels.iter_mut().enumerate() {
            px[0] = norm(val(CfaPlane::R, i), gains[0]);
            px[1] = norm(gmean(i), gains[1]);
            px[2] = norm(val(CfaPlane::B, i), gains[2]);
        }
        // Same reason as the demosaic branch above: the gain in `norm` is
        // cancelled by the tone stage, so it must also be applied on the far
        // side of that normalisation. This is the identity when no exposure
        // was asked for -- `exp2(0)` is exactly 1.0 and `x * 1.0` is `x`
        // bit-for-bit -- so the byte-frozen linear renders cannot move.
        let dev = space
            .develop(matrix.map(|r| {
                let r = r.with_saturation(levels, gains, eg);
                match headroom {
                    Some(f) => r.with_fused_headroom(f),
                    None => r,
                }
            }))
            .with_exposure_gain(eg);
        if let Some(progress) = progress {
            progress.render_step("develop", "finished");
            progress.render_step("write", "started");
        }
        image_out::write_binned(path, geom.width, geom.height, &lin, &dev)?;
        if let Some(progress) = progress {
            progress.render_step("write", "finished");
        }
        eprintln!();
        eprintln!(
            "wrote           : {} ({} x {}, 16-bit RGB, {}, binned from one 2x2 quad per pixel)",
            path.display(),
            geom.width,
            geom.height,
            dev.caveat()
        );
        return Ok(());
    }

    // ------------------------------------------------------------------
    // The measurement path. **Byte-frozen.**
    //
    // Exposure cannot reach here: the branch above claims every case where the
    // gain is not the identity, precisely so that this arithmetic stays
    // textually untouched. See docs/research/M100-exposure.md section 4.
    //
    // Every quality number in the corpus was measured on the file this branch
    // writes. The arithmetic below is exactly what shipped before M85 --
    // clamp before the curve, no matrix, no demosaic -- and
    // `docs/research/M85-output-correctness.md` carries the SHA-256 proof that
    // it still emits the identical bytes. Do not refactor it into the helpers
    // above for tidiness; the tidiness is not worth re-measuring the corpus.
    //
    // The one thing that moved is that `(raw - levels.black).max(0.0)` now
    // happens inside `val`/`gmean` rather than inside `encode`. Same operations,
    // same order, same operands; it moved because the band merge folds planes
    // that are already black-subtracted and one develop path serving both
    // backends beats a second copy of this arithmetic that can drift from it.
    // ------------------------------------------------------------------
    let encode = |v: f32, gain: f32| -> u16 {
        let v = (v * gain / range).min(1.0);
        let v = if srgb { srgb_encode(v) } else { v };
        (v * u16::MAX as f32 + 0.5) as u16
    };

    let mut rgb = vec![0u16; n * 3];
    let (pixels, _) = rgb.as_chunks_mut::<3>();
    for (i, px) in pixels.iter_mut().enumerate() {
        px[0] = encode(val(CfaPlane::R, i), gains[0]);
        px[1] = encode(gmean(i), gains[1]);
        px[2] = encode(val(CfaPlane::B, i), gains[2]);
    }
    // Describing the bytes is not the same as changing them. `Develop` here is
    // a *statement* of what this branch did -- camera-native primaries, no
    // matrix, curve only if asked -- and the arithmetic above deliberately does
    // not route through `image_out::develop_pixel`. The file gains an
    // ImageDescription tag and its pixels are untouched, which is why the
    // byte-freeze rows move for a reason that has to be written down.
    let dev = image_out::Develop::measurement(srgb);
    if !space.is_measurement() {
        // A colorimetric space was asked for and we are in the branch that
        // cannot deliver one: the body has no characterisation, so there is no
        // matrix to apply and `--linear-srgb` has just become a no-op. The
        // caveat below states the space correctly, but a caveat is easy to
        // scroll past, and the file that results is byte-identical to a default
        // render while carrying a name that says otherwise. Say it loudly --
        // this is the one path on which the flag still silently does nothing,
        // and it is the reason the interim guard in `main.rs` existed.
        eprintln!();
        eprintln!("WARNING         : no colour characterisation for this body, so the requested");
        eprintln!(
            "                  colorimetric space could not be reached. Emitting camera-native"
        );
        eprintln!(
            "                  primaries instead of inventing a matrix. Do NOT treat this file"
        );
        eprintln!("                  as being in a stated colour space.");
    }
    if let Some(progress) = progress {
        progress.render_step("develop", "finished");
        progress.render_step("write", "started");
    }
    image_out::write_rgb16_described(path, geom.width as u32, geom.height as u32, &rgb, &dev)?;
    if let Some(progress) = progress {
        progress.render_step("write", "finished");
    }
    eprintln!();
    eprintln!(
        "wrote           : {} ({} x {}, 16-bit RGB, {}, binned from one 2x2 quad per pixel)",
        path.display(),
        geom.width,
        geom.height,
        // One source of truth for the caveat, so the terminal line and the
        // ImageDescription tag written above can never disagree.
        dev.caveat()
    );
    Ok(())
}

#[cfg(test)]
#[path = "merge_cmd/repair-order-tests.rs"]
mod repair_order_tests;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn finish_check_refuses_a_typo_and_keeps_its_values() {
        assert!(!finish_check_from(None).unwrap());
        for off in ["", "0", "off", " 0 "] {
            assert!(!finish_check_from(Some(off)).unwrap(), "{off:?}");
        }
        assert!(finish_check_from(Some("1")).unwrap());
        assert!(finish_check_from(Some(" 1\n")).unwrap());
        for typo in ["on", "true", "l", "2"] {
            let err = finish_check_from(Some(typo)).unwrap_err().to_string();
            assert!(err.starts_with("STREHL_FINISH_CHECK="), "{typo:?}: {err}");
        }
    }

    #[test]
    fn device_finish_refuses_a_typo_and_keeps_its_values() {
        assert!(!device_finish_off_from(None).unwrap());
        for on in ["", "on", "1", " on "] {
            assert!(!device_finish_off_from(Some(on)).unwrap(), "{on:?}");
        }
        // `off` in any case, as before.
        for off in ["off", "OFF", " Off\n"] {
            assert!(device_finish_off_from(Some(off)).unwrap(), "{off:?}");
        }
        for typo in ["of", "0", "false", "cpu"] {
            let err = device_finish_off_from(Some(typo)).unwrap_err().to_string();
            assert!(err.starts_with("STREHL_DEVICE_FINISH="), "{typo:?}: {err}");
        }
    }

    #[test]
    fn gpu_prep_refuses_a_typo_and_keeps_its_values() {
        assert!(!gpu_prep_off_from(None).unwrap());
        for on in ["", "on", "1", " on "] {
            assert!(!gpu_prep_off_from(Some(on)).unwrap(), "{on:?}");
        }
        assert!(gpu_prep_off_from(Some("off")).unwrap());
        assert!(gpu_prep_off_from(Some(" off\n")).unwrap());
        for typo in ["of", "0", "OFF", "cpu"] {
            let err = gpu_prep_off_from(Some(typo)).unwrap_err().to_string();
            assert!(err.starts_with("STREHL_GPU_PREP="), "{typo:?}: {err}");
        }
    }

    #[cfg(feature = "native-gpu-gather")]
    mod native_gpu_gather_controls {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/native-gpu-gather/independent-tests.rs"
        ));
    }

    #[test]
    fn restoration_accepts_linear_kernels_and_refuses_clamped_catmull() {
        ensure_restoration_supported(Resampler::CatmullRom).unwrap();
        let e = ensure_restoration_supported(Resampler::ClampedCatmullRom)
            .expect_err("nonlinear restoration must be refused");
        let msg = e.to_string();
        assert!(msg.contains("clamped-catmull"), "{msg}");
        assert!(msg.contains("nonlinear"), "{msg}");
    }

    fn extraction_fixture() -> (Vec<u16>, usize, usize, usize, PlaneGeometry) {
        let full = PlaneGeometry {
            width: 4,
            height: 3,
        };
        let active_x = 2;
        let active_y = 1;
        let stride = active_x + 2 * full.width + 3;
        let rows = active_y + 2 * full.height + 2;
        let mut data = vec![60_000u16; stride * rows];
        for y in 0..2 * full.height {
            for x in 0..2 * full.width {
                data[(active_y + y) * stride + active_x + x] = 1_000 + (100 * y + x) as u16;
            }
        }
        (data, stride, active_x, active_y, full)
    }

    #[test]
    fn crop_domain_extracts_at_full_origin_and_excludes_every_outside_sample() {
        let (data, stride, active_x, active_y, full) = extraction_fixture();
        let rect = align_cmd::CropRect {
            x: 1,
            y: 1,
            width: 2,
            height: 1,
        };
        let domain = PyramidDomain::cropped(full, rect).unwrap();
        let mut baseline = (0..BAND_PLANES)
            .map(|_| vec![0.0; domain.analysis().pixels()])
            .collect::<Vec<_>>();
        extract_planes(
            &data,
            stride,
            active_x,
            active_y,
            500.0,
            domain,
            &BAND_PLANE_OFFSETS,
            &mut baseline,
        )
        .unwrap();

        for (plane, (dx, dy)) in BAND_PLANE_OFFSETS.iter().copied().enumerate() {
            let expected = (0..rect.width)
                .map(|x| {
                    let source_y = 2 * rect.y + dy;
                    let source_x = 2 * (rect.x + x) + dx;
                    f32::from(data[(active_y + source_y) * stride + active_x + source_x]) - 500.0
                })
                .collect::<Vec<_>>();
            assert_eq!(baseline[plane], expected, "CFA plane {plane}");
        }

        // The plant: replace every active sample outside the promised
        // rectangle by a large value. A late crop would still let these values
        // enter luma, local energy and every reduced level; compact extraction
        // must make them unobservable.
        let mut poisoned = data.clone();
        for y in 0..full.height {
            for x in 0..full.width {
                if x >= rect.x && x < rect.x + rect.width && y >= rect.y && y < rect.y + rect.height
                {
                    continue;
                }
                for (dx, dy) in BAND_PLANE_OFFSETS {
                    poisoned[(active_y + 2 * y + dy) * stride + active_x + 2 * x + dx] = 65_000;
                }
            }
        }
        let mut after_outside_plant = (0..BAND_PLANES)
            .map(|_| vec![0.0; domain.analysis().pixels()])
            .collect::<Vec<_>>();
        extract_planes(
            &poisoned,
            stride,
            active_x,
            active_y,
            500.0,
            domain,
            &BAND_PLANE_OFFSETS,
            &mut after_outside_plant,
        )
        .unwrap();
        assert_eq!(
            after_outside_plant, baseline,
            "a sample outside Crop entered the prepared pyramid planes"
        );

        // Specificity: an inside-domain plant must remain visible.
        poisoned[(active_y + 2 * rect.y) * stride + active_x + 2 * rect.x] += 1;
        let mut after_inside_plant = (0..BAND_PLANES)
            .map(|_| vec![0.0; domain.analysis().pixels()])
            .collect::<Vec<_>>();
        extract_planes(
            &poisoned,
            stride,
            active_x,
            active_y,
            500.0,
            domain,
            &BAND_PLANE_OFFSETS,
            &mut after_inside_plant,
        )
        .unwrap();
        assert_ne!(after_inside_plant, baseline);
    }

    #[test]
    fn crop_domain_whole_plane_keeps_the_historical_addressing() {
        let (data, stride, active_x, active_y, full) = extraction_fixture();
        let domain = PyramidDomain::whole(full);
        let mut got = vec![vec![0.0; full.pixels()]];
        extract_planes(
            &data,
            stride,
            active_x,
            active_y,
            500.0,
            domain,
            &BAND_PLANE_OFFSETS[..1],
            &mut got,
        )
        .unwrap();
        let expected = (0..full.height)
            .flat_map(|y| {
                let data = &data;
                (0..full.width).map(move |x| {
                    f32::from(data[(active_y + 2 * y) * stride + active_x + 2 * x]) - 500.0
                })
            })
            .collect::<Vec<_>>();
        assert_eq!(got[0], expected);
    }

    #[test]
    fn crop_domain_rejects_empty_overflow_and_out_of_bounds_rectangles() {
        let full = PlaneGeometry {
            width: 10,
            height: 8,
        };
        for rect in [
            align_cmd::CropRect {
                x: 0,
                y: 0,
                width: 0,
                height: 1,
            },
            align_cmd::CropRect {
                x: 9,
                y: 0,
                width: 2,
                height: 1,
            },
            align_cmd::CropRect {
                x: usize::MAX,
                y: 0,
                width: 2,
                height: 1,
            },
        ] {
            assert!(
                PyramidDomain::cropped(full, rect).is_err(),
                "accepted invalid {rect:?}"
            );
        }
    }

    #[test]
    fn crop_domain_writer_reads_compact_indices_without_a_second_crop() {
        let full = PlaneGeometry {
            width: 10,
            height: 8,
        };
        let domain = PyramidDomain::cropped(
            full,
            align_cmd::CropRect {
                x: 3,
                y: 2,
                width: 2,
                height: 2,
            },
        )
        .unwrap();
        let planes = vec![
            vec![10.0, 11.0, 12.0, 13.0],
            vec![20.0, 21.0, 22.0, 23.0],
            vec![30.0, 31.0, 32.0, 33.0],
            vec![40.0, 41.0, 42.0, 43.0],
        ];
        let merged = Merged::Bands {
            domain,
            planes: &planes,
        };
        assert_eq!(merged.geometry(), domain.analysis());
        assert_eq!(merged.value(CfaPlane::R, 0, 512.0), 10.0);
        assert_eq!(merged.value(CfaPlane::R, 3, 512.0), 13.0);
        assert_eq!(merged.green_mean(0, 512.0), 25.0);
    }

    #[test]
    fn crop_domain_requires_an_actual_covered_fit() {
        let full = PlaneGeometry {
            width: 10,
            height: 8,
        };
        assert!(pyramid_domain(full, align_cmd::CoverMode::Crop, None).is_err());
        assert!(
            pyramid_domain(
                full,
                align_cmd::CoverMode::Crop,
                Some(&align_cmd::CoverFit::Uncovered)
            )
            .is_err()
        );
        assert_eq!(
            pyramid_domain(full, align_cmd::CoverMode::Scale, None).unwrap(),
            PyramidDomain::whole(full)
        );
    }

    #[test]
    fn cover_backend_refuses_only_estimator_crop_and_keeps_scale_default() {
        assert_eq!(align_cmd::DEFAULT_COVER_MODE, align_cmd::CoverMode::Scale);
        let error =
            preflight_cover_backend_support(MergeBackend::Estimator, align_cmd::CoverMode::Crop)
                .unwrap_err()
                .to_string();
        assert!(error.contains("REFUSING TO RENDER"));
        assert!(error.contains("--merge pyramid --cover crop"));
        preflight_cover_backend_support(MergeBackend::Pyramid, align_cmd::CoverMode::Crop).unwrap();
        preflight_cover_backend_support(MergeBackend::Estimator, align_cmd::CoverMode::Scale)
            .unwrap();
    }

    /// Ladder **shapes** for exercising the solver, generated rather than
    /// measured, and that is deliberate.
    ///
    /// Every property the solver has — a rung round-trips to its own gate, a
    /// solved gate inverts back to its target, a target outside the ladder is
    /// refused — holds for **any** monotone ladder. Asserting them against
    /// generated ladders therefore tests strictly *more* than asserting them
    /// against five frozen measurements, and cannot go stale when the pipeline
    /// is recalibrated. The generated family spans `n_eff(2.0)` from 1.07 to
    /// 23.6, which brackets the real corpus's measured 1.177 to 14.386.
    fn generated_ladders() -> Vec<(String, [(f64, f64); 4])> {
        let mut out = Vec::new();
        for p in [0.5_f64, 1.0, 1.5, 2.0, 2.5] {
            for a in [0.1_f64, 0.5, 1.5, 4.0] {
                let rung = |g: f64| (g, 1.0 + a * g.powf(p));
                out.push((
                    format!("a={a} p={p}"),
                    [rung(0.5), rung(1.0), rung(2.0), rung(4.0)],
                ));
            }
        }
        out
    }

    /// The one real ladder still defensible as current, kept so the solver sees
    /// a measured shape and not only analytic ones.
    ///
    /// `109MSDCF` is ISO 160, which puts it outside **both** of the day's
    /// calibration changes: `2a4f5c5` moved only ISO 50, and `f95f6f4` moved
    /// only ISO >= 400. M52 re-measured its gate-2.0 rung against the current
    /// pipeline and got 2.891 against fact 324's 2.891 — the only one of the
    /// five that reproduced exactly. The other four rungs are M38's and are not
    /// independently re-confirmed, so nothing below asserts their values.
    const LADDER_109MSDCF: [(f64, f64); 4] =
        [(0.5, 1.414), (1.0, 1.884), (2.0, 2.891), (4.0, 4.987)];

    /// M52's solved gates for `n_eff = 3`, all seven stacks, measured against
    /// the current pipeline and cross-checked by an independent Python merge
    /// agreeing with the shipped binary to <= 0.09%.
    /// `docs/research/M52-gate-cluster-verified.md` section 4.3, commit `f094c37`.
    ///
    /// **This is a dated snapshot and it will be wrong again.** It was wrong
    /// within one day twice already: `2a4f5c5` (09:41) moved the ISO-50 stacks
    /// and `f95f6f4` (11:17) moved every ISO >= 400 stack. What is asserted
    /// against it below is deliberately **one-sided**, so that the next
    /// calibration change makes these assertions *more* true rather than
    /// quietly false. See `no_single_gate_calibrates_across_the_corpus`.
    const SOLVED_GATES_M52: [(&str, f64); 7] = [
        ("coffee-bean", 0.7618),
        ("112MSDCF", 1.1323),
        ("113MSDCF", 1.3231),
        ("109MSDCF", 2.0964),
        ("119MSDCF", 2.1485),
        ("coffee-bubbles", 3.2144),
        ("foam", 21.9934),
    ];

    fn gate_of(s: Solve) -> f64 {
        match s {
            Solve::Gate(g) => g,
            other => panic!("expected a solved gate, got {other:?}"),
        }
    }

    #[test]
    fn log_log_interpolation_is_exact_on_a_power_law() {
        // n = g^2. The gate for n = 2 is sqrt(2), exactly, and log-log
        // recovers it because a power law is a straight line in log-log.
        // This is the whole reason the solve is not linear: linear
        // interpolation on the same rungs returns 1.3333, which is n = 1.78 —
        // 11% short of the target, biased the same way on every stack.
        let g = gate_of(solve_gate_for_n_eff(
            &[(1.0, 1.0), (2.0, 4.0), (4.0, 16.0)],
            2.0,
        ));
        assert!(
            (g - std::f64::consts::SQRT_2).abs() < 1e-12,
            "log-log gave {g}"
        );

        let linear = 1.0 + (2.0 - 1.0) / (4.0 - 1.0) * (2.0 - 1.0);
        assert!(
            (linear * linear - 2.0f64).abs() > 0.2,
            "linear interpolation must be visibly wrong here, or this test proves nothing"
        );
    }

    #[test]
    fn solving_at_a_rungs_own_value_returns_that_rungs_gate() {
        for (name, l) in generated_ladders() {
            for (gate, n) in l {
                let g = gate_of(solve_gate_for_n_eff(&l, n));
                assert!(
                    (g - gate).abs() < 1e-9,
                    "{name}: rung {gate} round-tripped to {g}"
                );
            }
        }
        for (gate, n) in LADDER_109MSDCF {
            let g = gate_of(solve_gate_for_n_eff(&LADDER_109MSDCF, n));
            assert!(
                (g - gate).abs() < 1e-9,
                "109MSDCF: rung {gate} round-tripped to {g}"
            );
        }
    }

    #[test]
    fn a_solved_gate_reproduces_its_target_when_fed_back() {
        // Interpolation is only honest if it inverts the ladder it came from.
        // Rebuild n_eff at the solved gate by interpolating the ladder the
        // other way, and require the target back. True of any monotone ladder,
        // so it is asserted over the generated family and not over a snapshot.
        let invert = |l: &[(f64, f64); 4], g: f64| {
            let w = l
                .windows(2)
                .find(|w| g >= w[0].0 && g <= w[1].0)
                .expect("gate in ladder");
            let f = (g.ln() - w[0].0.ln()) / (w[1].0.ln() - w[0].0.ln());
            (w[0].1.ln() + f * (w[1].1.ln() - w[0].1.ln())).exp()
        };
        let mut exercised = 0;
        for (name, l) in generated_ladders() {
            // Only ladders that actually bracket the target can be solved; the
            // rest are the refusal path and are covered separately.
            let (lo, hi) = (l[0].1, l[3].1);
            for target in [1.5, 2.0, 3.0, 5.0, 11.0] {
                if target <= lo || target >= hi {
                    continue;
                }
                let g = gate_of(solve_gate_for_n_eff(&l, target));
                let n = invert(&l, g);
                assert!(
                    (n - target).abs() < 1e-9,
                    "{name}: gate {g} inverted to n_eff {n}, wanted {target}"
                );
                exercised += 1;
            }
        }
        // Rule 36: a loop that skipped every case would pass silently.
        assert!(
            exercised > 40,
            "only {exercised} solves were actually exercised; this test would \
             pass vacuously if the generated family stopped bracketing the targets"
        );

        let g = gate_of(solve_gate_for_n_eff(&LADDER_109MSDCF, 3.0));
        let n = invert(&LADDER_109MSDCF, g);
        assert!(
            (n - 3.0).abs() < 1e-9,
            "109MSDCF: gate {g} inverted to n_eff {n}"
        );
    }

    /// **The claim, asserted one-sidedly — and that is the entire design.**
    ///
    /// This test replaces `the_solved_gate_spans_the_range_fact_324_claims`,
    /// which was green while two of its three assertions were false of the
    /// pipeline. It solved a frozen `LADDERS` fixture and compared the result
    /// against bands derived from *that same frozen measurement*, so subject
    /// and object were two copies of one stale snapshot. It could not fail when
    /// the pipeline moved, which is the only thing it existed to detect.
    ///
    /// The rule that generalises out of it: **a claim of the form "X is large"
    /// must be asserted as a one-sided bound, and the bound must be set from
    /// the threshold at which the claim stops meaning anything — never from the
    /// current measurement.** A two-sided band does not encode a claim, it
    /// encodes a measurement, and a measurement expires.
    ///
    /// The old test is the proof of its own rule. Its one-sided `hi / lo > 2.4`
    /// was *correctly calibrated all along*: the spread was 2.7215x before the
    /// ISO-50 gain fix and is 28.8703x after, and that assertion is true of
    /// both. Its two-sided companions — `lo` in `1.0..1.2`, `hi` in `2.7..3.1`
    /// — were false the moment the pipeline moved (`lo` is now 0.7618 and `hi`
    /// 21.9934) and had no way to say so. **The surviving assertion and the
    /// broken ones were in the same function; the difference was one-sidedness.**
    ///
    /// So the floors below are the ones that hold against **both** the pre-fix
    /// five-stack measurement and M52's post-fix seven-stack measurement. That
    /// is the only check available that distinguishes a floor encoding the
    /// claim from a floor encoding today's data, and it is how these two were
    /// chosen: 5.0 and 2.0 were tried first and rejected because they passed
    /// only the newer snapshot.
    ///
    /// A recalibration that ever made the corpus agree would fail this test.
    /// That is correct: it would be the discovery that the gate had become a
    /// calibration after all, and it should stop the build.
    #[test]
    fn no_single_gate_calibrates_across_the_corpus() {
        let gates: Vec<f64> = SOLVED_GATES_M52.iter().map(|(_, g)| *g).collect();
        let lo = gates.iter().copied().fold(f64::INFINITY, f64::min);
        let hi = gates.iter().copied().fold(f64::NEG_INFINITY, f64::max);

        // 2.7215x pre-fix, 28.8703x post-fix. A gate whose required value moves
        // 2.4x across subjects is already not a calibration.
        assert!(
            hi / lo > 2.4,
            "solved gates spanned only {:.4}x ({lo:.4} to {hi:.4}). The claim is \
             that no fixed gate is a calibration; a spread this small would mean \
             it had become one. That is a finding to investigate, not a bound to \
             relax",
            hi / lo
        );

        // The claim is about the corpus, not about its two extremes: a single
        // outlier stack would produce a wide spread while the gate still
        // transferred among the rest. 1.8580x pre-fix, 2.8388x post-fix.
        let mut sorted = gates.clone();
        sorted.sort_by(|a, b| a.partial_cmp(b).expect("no NaN"));
        let q1 = sorted[1];
        let q3 = sorted[sorted.len() - 2];
        assert!(
            q3 / q1 > 1.5,
            "discarding the extremes, the gates spanned only {:.4}x ({q1:.4} to \
             {q3:.4}); the spread would then be one outlier rather than a \
             property of the corpus",
            q3 / q1
        );

        // A cross-implementation check, and the one assertion here with a
        // subject distinct from its object. M52 solved 109MSDCF's gate with an
        // independent Python merge and got 2.0964; this crate's own solver, on
        // its own copy of that ladder, must agree. 109MSDCF is the control
        // stack precisely because ISO 160 is untouched by both of the day's
        // calibration commits, and indeed its solved gate is 2.0963 pre-fix
        // against 2.0964 post-fix while the ISO-50 stacks moved by 26% and 94%.
        let ours = gate_of(solve_gate_for_n_eff(&LADDER_109MSDCF, 3.0));
        let theirs = SOLVED_GATES_M52
            .iter()
            .find(|(n, _)| *n == "109MSDCF")
            .expect("109MSDCF is in the snapshot")
            .1;
        assert!(
            (ours - theirs).abs() < 1e-3,
            "this crate solved 109MSDCF to {ours:.4} where M52's independent \
             implementation got {theirs:.4}"
        );
    }

    /// `foam` cannot reach `n_eff = 3` anywhere on the shipped 0.5-4.0 ladder,
    /// so the solver must refuse rather than extrapolate a gate from a ladder
    /// that never got there.
    ///
    /// This one is behavioural rather than a snapshot: it asserts a *code path*
    /// against real measured rungs, and `foam` would have to more than double
    /// its `n_eff` before the assertion changed meaning. Both rungs are M52's,
    /// section 4.3, and M52 quotes the shipped solver's own reply verbatim —
    /// *"target n_eff 3.000 is above the ladder: gate 4.0000 reaches only
    /// 1.361"* — so this is a cross-check against an independent run, not
    /// against itself.
    #[test]
    fn a_stack_the_shipped_ladder_cannot_reach_is_refused_not_extrapolated() {
        let foam = [(2.0, 1.177), (4.0, 1.361)];
        match solve_gate_for_n_eff(&foam, 3.0) {
            Solve::AboveLadder {
                highest_gate,
                highest,
            } => {
                assert!((highest_gate - 4.0).abs() < 1e-12, "got {highest_gate}");
                assert!((highest - 1.361).abs() < 1e-12, "got {highest}");
            }
            other => panic!(
                "foam reaches only n_eff 1.361 at the top of the shipped ladder, so \
                 solving it for 3.0 must refuse; got {other:?}. Extrapolating here \
                 would invent a gate no measurement supports"
            ),
        }
    }

    #[test]
    fn a_target_outside_the_ladder_is_refused_rather_than_extrapolated() {
        let l = [(0.5, 1.414), (1.0, 1.884), (2.0, 2.891)];
        assert!(matches!(
            solve_gate_for_n_eff(&l, 1.1),
            Solve::BelowLadder { .. }
        ));
        assert!(matches!(
            solve_gate_for_n_eff(&l, 9.0),
            Solve::AboveLadder { .. }
        ));
        // And the boundary rungs themselves still solve.
        assert!((gate_of(solve_gate_for_n_eff(&l, 1.414)) - 0.5).abs() < 1e-9);
        assert!((gate_of(solve_gate_for_n_eff(&l, 2.891)) - 2.0).abs() < 1e-9);
    }

    #[test]
    fn a_non_monotone_ladder_is_a_bug_and_is_reported_as_one() {
        // Admission is a threshold on a field fixed before the gate applies, so
        // a larger gate admits a superset. n_eff falling is impossible, and
        // interpolating across it would launder a bug into a number.
        let bad = [(0.5, 1.414), (1.0, 2.500), (2.0, 2.100)];
        assert!(matches!(
            solve_gate_for_n_eff(&bad, 2.2),
            Solve::Unusable(_)
        ));
    }

    #[test]
    fn degenerate_ladders_and_targets_are_refused() {
        assert!(matches!(
            solve_gate_for_n_eff(&[(1.0, 2.0)], 1.5),
            Solve::Unusable(_)
        ));
        assert!(matches!(solve_gate_for_n_eff(&[], 1.5), Solve::Unusable(_)));
        // n_eff cannot go below 1: the winner is admitted unconditionally.
        let l = [(0.5, 1.414), (2.0, 2.891)];
        assert!(matches!(solve_gate_for_n_eff(&l, 1.0), Solve::Unusable(_)));
        assert!(matches!(
            solve_gate_for_n_eff(&l, f64::NAN),
            Solve::Unusable(_)
        ));
        // Gate 0 is a valid measurement but not a valid log-log rung; the
        // caller filters it, and the solve refuses it if the filter is removed.
        assert!(matches!(
            solve_gate_for_n_eff(&[(0.0, 1.0), (2.0, 2.9)], 2.0),
            Solve::Unusable(_)
        ));
    }

    #[test]
    fn an_unsorted_ladder_solves_the_same_as_a_sorted_one() {
        let sorted = [(0.5, 1.414), (1.0, 1.884), (2.0, 2.891), (4.0, 4.987)];
        let shuffled = [(2.0, 2.891), (0.5, 1.414), (4.0, 4.987), (1.0, 1.884)];
        let a = gate_of(solve_gate_for_n_eff(&sorted, 3.0));
        let b = gate_of(solve_gate_for_n_eff(&shuffled, 3.0));
        assert!((a - b).abs() < 1e-12, "{a} != {b}");
    }

    fn gaussian_noise(len: usize, sd: f32, mut state: u64) -> Vec<f32> {
        let mut uniform = || {
            state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = state;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        };
        (0..len)
            .map(|_| {
                let (u1, u2) = (uniform().max(1e-12), uniform());
                (f64::from(sd) * (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos())
                    as f32
            })
            .collect()
    }

    fn checker_signal_at(w: usize, h: usize, amplitude: f32) -> Vec<f32> {
        (0..w * h)
            .map(|i| {
                let (x, y) = (i % w, i / w);
                if ((x / 3) + (y / 3)) % 2 == 0 {
                    amplitude
                } else {
                    -amplitude
                }
            })
            .collect()
    }

    fn checker_signal(w: usize, h: usize) -> Vec<f32> {
        checker_signal_at(w, h, 200.0)
    }

    fn box_blur_3x3(v: &[f32], w: usize, h: usize) -> Vec<f32> {
        let mut out = vec![0.0; v.len()];
        for y in 0..h {
            for x in 0..w {
                let mut sum = 0.0;
                for dy in [h - 1, 0, 1] {
                    for dx in [w - 1, 0, 1] {
                        sum += v[((y + dy) % h) * w + (x + dx) % w];
                    }
                }
                out[y * w + x] = sum / 9.0;
            }
        }
        out
    }

    fn synthetic_controlled(
        signal: &[f32],
        w: usize,
        h: usize,
        model_sd: f32,
        inflation: f32,
        seed: u64,
    ) -> ControlledDetail {
        let actual_sd = model_sd * inflation;
        let flat = gaussian_noise(w * h, actual_sd, seed);
        let detail_noise = gaussian_noise(w * h, actual_sd, seed ^ 0xD1B5_4A32_D192_ED03);
        let detail: Vec<f32> = signal
            .iter()
            .zip(detail_noise)
            .map(|(s, n)| *s + n)
            .collect();
        let sigma = vec![model_sd; w * h];
        cross_fitted_detail(
            GradientRoi::new(&detail, &sigma, w, h),
            GradientRoi::new(&flat, &sigma, w, h),
        )
        .expect("synthetic ROIs are valid")
    }

    fn harmonic(n: usize) -> f64 {
        (1..=n).map(|k| 1.0 / k as f64).sum()
    }

    fn measured_retention(retention: DetailRetention, context: &str) -> f64 {
        match retention {
            DetailRetention::Measured(value) => value,
            DetailRetention::NotMeasurable => {
                panic!("{context}: selector target unexpectedly NOT-MEASURABLE")
            }
        }
    }

    #[test]
    fn gradient_noise_moments_match_a_dense_covariance_calculation() {
        let (w, h, x0, x1) = (6usize, 5usize, 1usize, 5usize);
        let sigma: Vec<f32> = (0..w * h).map(|i| 0.75 + (i % 7) as f32 * 0.2).collect();
        let power = gradient_power_columns(&vec![0.0; w * h], &sigma, w, h, x0, x1);
        let mut edges = Vec::new();
        for y in 0..h - 1 {
            for x in x0..x1 - 1 {
                let i = y * w + x;
                edges.push([(i, -1.0f64), (i + 1, 1.0)]);
                edges.push([(i, -1.0f64), (i + w, 1.0)]);
            }
        }
        let covariance = |a: &[(usize, f64); 2], b: &[(usize, f64); 2]| {
            let mut value = 0.0;
            for (ia, ca) in a {
                for (ib, cb) in b {
                    if ia == ib {
                        value += ca * cb * f64::from(sigma[*ia]).powi(2);
                    }
                }
            }
            value
        };
        let expected_noise = edges.iter().map(|edge| covariance(edge, edge)).sum::<f64>();
        let expected_covariance_square = edges
            .iter()
            .flat_map(|a| edges.iter().map(move |b| covariance(a, b).powi(2)))
            .sum::<f64>();
        assert!((power.noise_sum - expected_noise).abs() < 1e-10);
        assert!(
            (power.noise_covariance_square_sum - expected_covariance_square).abs() < 1e-9,
            "{} != {}",
            power.noise_covariance_square_sum,
            expected_covariance_square
        );
    }

    #[test]
    fn selection_noise_null_is_not_a_retention_target_across_frame_counts() {
        let (w, h, sd) = (512usize, 512usize, 20.0f32);
        let no_signal = vec![0.0; w * h];
        for (j, n) in [22usize, 130, 299].into_iter().enumerate() {
            let max_scale = harmonic(n).sqrt() as f32;
            let averaged_scale = (1.0 + 0.35 * (harmonic(n) - 1.0)).sqrt() as f32;
            let selector = synthetic_controlled(&no_signal, w, h, sd, max_scale, 0x1000 + j as u64);
            let candidate =
                synthetic_controlled(&no_signal, w, h, sd, averaged_scale, 0x2000 + j as u64);
            let retention = equal_noise_retention(candidate, selector);
            eprintln!(
                "M80 N={n} noise: selector_structure={:.6} candidate_structure={:.6} \
                 selector_q={:+.6} selector_se={:.6} selector_z={:+.6} \
                 retention={retention:?} fitted_k={:.6}/{:.6}",
                selector.structure,
                candidate.structure,
                selector.signal_power,
                selector.signal_standard_error,
                selector.signal_power / selector.signal_standard_error,
                candidate.inflation_left,
                candidate.inflation_right
            );
            assert!(
                matches!(retention, DetailRetention::NotMeasurable),
                "noise null N={n}: selector target must be NOT-MEASURABLE, got \
                 q={:+.6}, se={:.6}, z={:+.6}, retention={retention:?}",
                selector.signal_power,
                selector.signal_standard_error,
                selector.signal_power / selector.signal_standard_error
            );
            assert!(
                (0.90..=1.10).contains(&candidate.structure),
                "noise null N={n}: STRUCTURE must read 1, got {:.6}; fitted k={:.4}/{:.4}, \
                 planted inflation={averaged_scale:.4}",
                candidate.structure,
                candidate.inflation_left,
                candidate.inflation_right
            );
        }
    }

    #[test]
    fn selector_detectability_false_answers_match_the_registered_noise_model() {
        let (w, h, sd) = (64usize, 64usize, 20.0f32);
        let no_signal = vec![0.0; w * h];
        for (j, n) in [22usize, 130, 299].into_iter().enumerate() {
            let inflation = harmonic(n).sqrt() as f32;
            let false_answers = (0..1_000usize)
                .filter(|trial| {
                    let seed = 0xD37E_C700_0000_0000u64 ^ ((j as u64) << 32) ^ (*trial as u64);
                    detail_target_is_measurable(synthetic_controlled(
                        &no_signal, w, h, sd, inflation, seed,
                    ))
                })
                .count();
            eprintln!(
                "M80 detectability null N={n}: false_answers={false_answers}/1000 \
                 nominal_alpha={DETAIL_FALSE_ANSWER_RATE:.3} registered_max=18"
            );
            assert!(
                false_answers <= 18,
                "detectability null N={n}: {false_answers}/1000 false measurable targets \
                 exceeds the registered binomial limit 18"
            );
        }
    }

    #[test]
    fn selector_detectability_has_a_noise_derived_contrast_transition() {
        const AMPLITUDES: [f32; 11] =
            [0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 128.0, 200.0];
        let (w, h, sd) = (512usize, 512usize, 20.0f32);
        let unit_signal = checker_signal_at(w, h, 1.0);
        let zero_sigma = vec![0.0; w * h];
        let unit_left = gradient_power_columns(&unit_signal, &zero_sigma, w, h, 0, w / 2);
        let unit_right = gradient_power_columns(&unit_signal, &zero_sigma, w, h, w / 2, w);
        let unit_gradient_power = (unit_left.raw_sum + unit_right.raw_sum)
            / (unit_left.samples + unit_right.samples) as f64;

        for (j, n) in [22usize, 130, 299].into_iter().enumerate() {
            let inflation = harmonic(n).sqrt() as f32;
            let seed = 0xC017_A570_0000_0000u64 ^ j as u64;
            let mut states = Vec::new();
            let mut predicted_transition = None;
            for amplitude in AMPLITUDES {
                let signal = checker_signal_at(w, h, amplitude);
                let selector = synthetic_controlled(&signal, w, h, sd, inflation, seed);
                let measurable = detail_target_is_measurable(selector);
                let predicted = (DETAIL_DETECTION_Z * selector.signal_standard_error
                    / unit_gradient_power)
                    .sqrt();
                predicted_transition.get_or_insert(predicted);
                states.push((amplitude, measurable));
                eprintln!(
                    "M80 contrast N={n}: amplitude={amplitude:7.1} q={:+10.4} \
                     se={:8.4} z={:+8.3} target={}",
                    selector.signal_power,
                    selector.signal_standard_error,
                    selector.signal_power / selector.signal_standard_error,
                    if measurable {
                        "MEASURABLE"
                    } else {
                        "NOT-MEASURABLE"
                    }
                );
            }
            assert!(
                !states[0].1,
                "contrast N={n}: zero amplitude was measurable"
            );
            assert!(
                states.last().is_some_and(|(_, measurable)| *measurable),
                "contrast N={n}: amplitude 200 was not measurable"
            );
            let first = states
                .iter()
                .position(|(_, measurable)| *measurable)
                .expect("amplitude 200 must be measurable");
            assert!(
                states[first..].iter().all(|(_, measurable)| *measurable),
                "contrast N={n}: detectability returned to N/A after first answer: {states:?}"
            );
            let observed = f64::from(states[first].0);
            let predicted = predicted_transition.expect("the contrast ladder is non-empty");
            let ratio = observed / predicted;
            eprintln!(
                "M80 contrast transition N={n}: predicted={predicted:.6} DN \
                 first_measurable={observed:.6} DN ratio={ratio:.6}"
            );
            assert!(
                (0.5..=2.0).contains(&ratio),
                "contrast N={n}: first measurable {observed:.6} DN is not within one \
                 factor-two rung of predicted {predicted:.6} DN (ratio {ratio:.6})"
            );
        }
    }

    #[test]
    fn cross_fitted_metric_keeps_detail_and_detects_blur_across_frame_counts() {
        let (w, h, sd) = (512usize, 512usize, 20.0f32);
        let signal = checker_signal(w, h);
        let blurred = box_blur_3x3(&signal, w, h);
        let zero = vec![0.0; w * h];
        let clean_metric = detail_metrics(&signal, &zero, w, h);
        let blur_metric = detail_metrics(&blurred, &zero, w, h);
        let planted_retention = blur_metric.raw_rms / clean_metric.raw_rms;
        eprintln!("M80 positive plant: clean-to-blur gradient retention={planted_retention:.6}");
        assert!(
            planted_retention <= 0.75,
            "positive control cannot express failure: 3x3 blur retained \
             {planted_retention:.6} of gradient amplitude"
        );

        let mut clean_retentions = Vec::new();
        for (j, n) in [22usize, 130, 299].into_iter().enumerate() {
            let max_scale = harmonic(n).sqrt() as f32;
            let averaged_scale = (1.0 + 0.35 * (harmonic(n) - 1.0)).sqrt() as f32;
            let selector = synthetic_controlled(&signal, w, h, sd, max_scale, 0x3000 + j as u64);
            let clean = synthetic_controlled(&signal, w, h, sd, averaged_scale, 0x4000 + j as u64);
            let blur = synthetic_controlled(&blurred, w, h, sd, averaged_scale, 0x5000 + j as u64);
            let clean_retention =
                measured_retention(equal_noise_retention(clean, selector), "clean detail");
            let blur_retention =
                measured_retention(equal_noise_retention(blur, selector), "blurred detail");
            eprintln!(
                "M80 N={n} detail: structure={:.6} clean_retention={clean_retention:.6} \
                 blur_retention={blur_retention:.6}",
                clean.structure
            );
            assert!(
                clean.structure >= 3.0,
                "detail control N={n}: STRUCTURE was {:.6}",
                clean.structure
            );
            assert!(
                (0.95..=1.05).contains(&clean_retention),
                "detail control N={n}: unchanged signal retained {clean_retention:.6}"
            );
            assert!(
                blur_retention <= 0.80,
                "detail control N={n}: planted blur retained {blur_retention:.6}"
            );
            clean_retentions.push(clean_retention);
        }
        let lo = clean_retentions
            .iter()
            .copied()
            .fold(f64::INFINITY, f64::min);
        let hi = clean_retentions
            .iter()
            .copied()
            .fold(f64::NEG_INFINITY, f64::max);
        assert!(
            hi - lo <= 0.05,
            "unchanged detail moved {:.6} across N: {clean_retentions:?}",
            hi - lo
        );
    }

    #[test]
    fn the_isotropic_column_is_the_analytic_value_on_a_linear_ramp() {
        // A ramp of slope s in x and t in y has |grad| = sqrt(s^2 + t^2)
        // everywhere, so this pins both the differences and the normalisation.
        let (w, h) = (16usize, 12usize);
        let (s, t) = (3.0f32, 4.0f32);
        let v: Vec<f32> = (0..w * h)
            .map(|i| s * (i % w) as f32 + t * (i / w) as f32)
            .collect();
        let m = detail_metrics(&v, &vec![0.0; w * h], w, h);
        assert!(
            (m.iso_mean - 5.0).abs() < 1e-6,
            "ramp gradient should be exactly 5, got {}",
            m.iso_mean
        );
        assert!(
            (m.m2_pooled_abs - 3.5).abs() < 1e-6,
            "pooled should be 0.5*(3+4), got {}",
            m.m2_pooled_abs
        );
    }

    #[test]
    fn the_corrected_column_falls_under_blur_which_is_the_property_it_is_used_for() {
        // The model-only component still has to detect the collapse fact 24
        // measured. The shipping invariant wraps this power in a cross-fitted
        // selection correction; noise is zero here so both forms reduce to the
        // same optical fall.
        let (w, h) = (64usize, 64usize);
        let sharp: Vec<f32> = (0..w * h)
            .map(|i| {
                if ((i % w) / 4 + (i / w) / 4) % 2 == 0 {
                    1000.0
                } else {
                    0.0
                }
            })
            .collect();
        let mut blurred = vec![0.0f32; w * h];
        for y in 1..h - 1 {
            for x in 1..w - 1 {
                let mut acc = 0.0;
                for dy in 0..3 {
                    for dx in 0..3 {
                        acc += sharp[(y + dy - 1) * w + (x + dx - 1)];
                    }
                }
                blurred[y * w + x] = acc / 9.0;
            }
        }
        let zero = vec![0.0f32; w * h];
        let a = detail_metrics(&sharp, &zero, w, h);
        let b = detail_metrics(&blurred, &zero, w, h);
        assert!(a.corrected_rms > 0.0 && b.corrected_rms > 0.0);
        assert!(
            b.corrected_rms < 0.75 * a.corrected_rms,
            "blur must cut the corrected metric substantially: sharp {}, blurred {}",
            a.corrected_rms,
            b.corrected_rms
        );
    }

    #[test]
    fn the_m2_convention_column_reproduces_the_independently_identified_definition() {
        // M38 §1 identified fact 24's convention as mean(0.5*(|dx|+|dy|)) by
        // measurement, against an independent numpy implementation. This pins
        // the Rust column to that definition on a field where it is hand
        // computable: a pure x-ramp of slope 3 has |dx| = 3, |dy| = 0, so the
        // pooled value is 1.5 while the isotropic value is 3.
        let (w, h) = (8usize, 8usize);
        let v: Vec<f32> = (0..w * h).map(|i| 3.0 * (i % w) as f32).collect();
        let s = vec![0.0f32; w * h];
        let m = detail_metrics(&v, &s, w, h);
        assert!((m.m2_pooled_abs - 1.5).abs() < 1e-9, "{}", m.m2_pooled_abs);
        assert!((m.iso_mean - 3.0).abs() < 1e-9, "{}", m.iso_mean);
        // With zero noise the correction must be inert, not merely small.
        assert_eq!(m.noise_rms, 0.0);
        assert!((m.corrected_rms - m.raw_rms).abs() < 1e-9);
    }

    #[test]
    fn the_noise_correction_removes_pure_noise_down_to_sampling_error() {
        // This pins ordinary, unselected noise subtraction only. M77 showed
        // that it says nothing about selected noise; the cross-fitted tests
        // above cover that separate term.
        let (w, h) = (256usize, 256usize);
        let sd = 20.0f32;
        let mut rng = 0x2545_F491_4F6C_DD1Du64;
        let mut next = || {
            rng = rng.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = rng;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        };
        let v: Vec<f32> = (0..w * h)
            .map(|_| {
                let (u1, u2) = (next().max(1e-12), next());
                (sd as f64 * (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()) as f32
            })
            .collect();
        let s = vec![sd; w * h];
        let m = detail_metrics(&v, &s, w, h);
        // Raw rms of pure noise is ~2*sd; the model predicts exactly that.
        assert!(
            (m.raw_rms / m.noise_rms - 1.0).abs() < 0.02,
            "model must predict pure noise: raw {} vs model {}",
            m.raw_rms,
            m.noise_rms
        );
        assert!(
            m.corrected_rms < 0.2 * m.raw_rms,
            "corrected should collapse on pure noise: {} vs raw {}",
            m.corrected_rms,
            m.raw_rms
        );
    }

    #[test]
    fn the_correction_leaves_signal_alone_while_removing_added_noise() {
        // The same unselected signal measured clean and with noise added must
        // give the same model-corrected value. Selection is deliberately absent
        // here and covered by the M80 controls above.
        let (w, h) = (256usize, 256usize);
        let signal: Vec<f32> = (0..w * h)
            .map(|i| {
                let (x, y) = ((i % w) as f32, (i / w) as f32);
                400.0 * (x * 0.11).sin() * (y * 0.07).cos()
            })
            .collect();
        let sd = 30.0f32;
        let mut rng = 0x1234_5678_9ABC_DEF0u64;
        let mut next = || {
            rng = rng.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = rng;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        };
        let noisy: Vec<f32> = signal
            .iter()
            .map(|v| {
                let (u1, u2) = (next().max(1e-12), next());
                v + (sd as f64 * (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos())
                    as f32
            })
            .collect();
        let clean = detail_metrics(&signal, &vec![0.0; w * h], w, h);
        let dirty = detail_metrics(&noisy, &vec![sd; w * h], w, h);
        assert!(
            dirty.raw_rms > 1.05 * clean.raw_rms,
            "noise must raise the uncorrected metric, else the test proves nothing: {} vs {}",
            dirty.raw_rms,
            clean.raw_rms
        );
        let rel = (dirty.corrected_rms / clean.corrected_rms - 1.0).abs();
        assert!(
            rel < 0.03,
            "corrected must be blind to added noise: clean {} vs noisy {} ({:.1}%)",
            clean.corrected_rms,
            dirty.corrected_rms,
            100.0 * rel
        );
    }

    #[test]
    fn degenerate_rois_do_not_panic() {
        assert_eq!(detail_metrics(&[1.0], &[1.0], 1, 1).corrected_rms, 0.0);
        assert_eq!(detail_metrics(&[1.0, 2.0], &[1.0, 1.0], 2, 1).iso_mean, 0.0);
    }

    /// **The detail invariant is ONE-SIDED and this test is what says so.**
    ///
    /// The orchestrator MEASURED, in a 1-D optics simulation calibrated to
    /// reproduce facts 12/27/28 to 3-4 digits (25 frames, oracle depth, latent
    /// mean|grad| 0.0392):
    ///
    /// | sigma | mean\|grad\| sel | wiener | grad corr sel | grad corr wiener |
    /// |---|---|---|---|---|
    /// | 0.010 | 0.0296 | 0.0367 | 0.8595 | 0.7538 |
    /// | 0.050 | 0.0455 | 0.0293 | 0.5592 | 0.6629 |
    ///
    /// At sigma 0.010 the Wiener merge has **24% more** gradient magnitude and
    /// **12% less** gradient correlation with the truth — the extra magnitude is
    /// ringing sitting where no edge exists. At sigma 0.050 argmax selection
    /// reads 0.0455, **above the ground truth's 0.0392**: pure noise inflating
    /// the metric past the true value.
    ///
    /// A two-sided reading scores both of those as wins. So `detail_verdict`
    /// must never return a passing string for a large increase, and this test
    /// fails if someone later "simplifies" it into `retention >= floor`.
    #[test]
    fn a_gradient_increase_is_never_scored_as_a_pass() {
        // Fact 24's collapse: -58% and -53%.
        assert_eq!(detail_verdict(0.42), "COLLAPSE");
        assert_eq!(detail_verdict(0.47), "COLLAPSE");
        // The orchestrator's plain-mean reproduction: -49% to -51%.
        assert_eq!(detail_verdict(0.51), "COLLAPSE");
        assert_eq!(detail_verdict(0.49), "COLLAPSE");

        // Identity and small measurement scatter are not verdicts.
        for r in [1.0, 1.02, 1.10] {
            assert_eq!(detail_verdict(r), "ok", "near-identity reading {r} flagged");
        }

        // And the direction that matters: a large rise is NOT a pass.
        for r in [1.6, 2.0, 5.0] {
            let v = detail_verdict(r);
            assert_ne!(v, "ok", "retention {r} was scored as acceptable");
            assert_eq!(v, "INVESTIG.");
        }
    }

    /// The merge's speckle companion has to be quoted at the same tolerance as
    /// `strehl stack`'s, or the two numbers are not comparable and the companion
    /// is worthless. One constant, in core, imported by both.
    #[test]
    fn the_speckle_companion_uses_the_same_tolerance_as_the_argmax_baseline() {
        assert_eq!(
            SPECKLE_TOLERANCE,
            strehl_core::stack::DEFAULT_SPECKLE_TOLERANCE
        );
        assert_eq!(SPECKLE_TOLERANCE, crate::stack::speckle_tolerance_in_use());
    }

    #[test]
    fn the_plan_is_bounded_by_memory_and_scales_down_as_accumulators_are_added() {
        let geom = PlaneGeometry::from_active(4688, 7028);
        let frame_bytes = 66_000_000;
        let one = Plan::new(105, geom, frame_bytes, 1, 0, 0);
        let eight = Plan::new(105, geom, frame_bytes, 8, 0, 0);
        let roi_bytes = 3_000_000;
        let with_detail_control = Plan::new(105, geom, frame_bytes, 1, 0, roi_bytes);
        assert!(
            eight.workers <= one.workers,
            "more accumulators must not license more workers: {} vs {}",
            eight.workers,
            one.workers
        );
        assert!(eight.workers >= 1);
        assert_eq!(with_detail_control.roi_bytes, roi_bytes);
        assert_eq!(
            with_detail_control.pass2_bytes - one.pass2_bytes,
            roi_bytes,
            "the compact selector ROIs must be priced into pass two"
        );
        assert!(with_detail_control.workers <= one.workers);
        // The budget is the thing that has to hold, in both passes.
        for p in [&one, &eight] {
            assert!(
                p.chunks * p.pass1_bytes.max(p.pass2_bytes) <= MEMORY_BUDGET_BYTES
                    || p.workers == 1,
                "plan exceeds the budget without being cornered at one worker"
            );
        }
    }

    /// The memory ratchet, extended for `--stats`. Two things have to hold and
    /// they pull in opposite directions: turning the statistics on must be
    /// **priced** (so it cannot license more workers than the budget pays for),
    /// and its price must be **constant in the frame count** (so the ratchet in
    /// SYNTHESIS §3.2.1 is not quietly broken by an O(frames) object).
    #[test]
    fn the_statistics_are_priced_into_the_plan_and_do_not_grow_with_the_stack() {
        let geom = PlaneGeometry::from_active(4688, 7028);
        let frame_bytes = 66_000_000;
        let off = Plan::new(105, geom, frame_bytes, 1, 0, 0);
        let on = Plan::new(105, geom, frame_bytes, 1, 1, 0);
        let with_placebo = Plan::new(105, geom, frame_bytes, 1, 2, 0);

        assert_eq!(off.stats_bytes, 0, "off must cost nothing");
        assert!(
            on.pass2_bytes > off.pass2_bytes,
            "the gather must be priced into pass two, not hidden outside it"
        );
        assert!(
            on.workers <= off.workers,
            "a bigger working set must not license more workers: {} vs {}",
            on.workers,
            off.workers
        );
        assert!(
            with_placebo.stats_bytes > on.stats_bytes,
            "the placebo is a second gather and must be paid for"
        );

        // Constant in the frame count: the whole point of the seam decision.
        for frames in [22usize, 33, 105, 400] {
            let p = Plan::new(frames, geom, frame_bytes, 1, 1, 0);
            assert_eq!(
                p.stats_bytes, on.stats_bytes,
                "{frames} frames changed the statistics footprint; it is supposed \
                 to be O(1) in the stack depth"
            );
        }

        // And it must genuinely beat the object it replaces at corpus depth.
        let px = geom.pixels();
        let volume_22 = px * 4 * 22;
        assert!(
            on.stats_bytes < volume_22,
            "{} B of statistics is not cheaper than a 22-frame fine focus volume \
             at {} B; the seam decision was wrong",
            on.stats_bytes,
            volume_22
        );
        assert!(on.workers >= 1);
        assert!(
            on.chunks * on.pass1_bytes.max(on.pass2_bytes) <= MEMORY_BUDGET_BYTES
                || on.workers == 1,
            "the statistics plan exceeds the budget without being cornered at one worker"
        );
    }

    #[test]
    fn every_frame_is_covered_exactly_once_by_the_chunking() {
        let geom = PlaneGeometry::from_active(4688, 7028);
        for frames in [1usize, 2, 7, 22, 33, 63, 79, 105] {
            let plan = Plan::new(frames, geom, 66_000_000, 3, 0, 0);
            let mut seen = vec![0u32; frames];
            for ci in 0..plan.chunks {
                let start = ci * plan.chunk_len;
                let end = (start + plan.chunk_len).min(frames);
                for s in seen.iter_mut().take(end).skip(start) {
                    *s += 1;
                }
            }
            assert!(
                seen.iter().all(|c| *c == 1),
                "{frames} frames: coverage was {seen:?}"
            );
        }
    }

    /// Both merge banners state which backend is the default, and both used to
    /// state it as a literal.
    ///
    /// Measured rather than supposed: a release binary built from this tree
    /// with `DEFAULT_MERGE_BACKEND` flipped to `Pyramid` printed `(--merge
    /// pyramid; reachable, NOT the default)` on a run where the pyramid *was*
    /// the default. The `--help` seam in `main.rs` did not catch it, because a
    /// banner is not help text -- it is the line every run prints, which makes
    /// it the copy a user is most likely to read and believe.
    #[test]
    fn both_merge_banners_state_the_role_the_constant_gives_them() {
        for backend in [MergeBackend::Estimator, MergeBackend::Pyramid] {
            let line = merge_banner(backend);
            let claims_default = line.contains("THE DEFAULT PATH");
            let claims_not = line.contains("NOT the default");
            assert_ne!(
                claims_default,
                claims_not,
                "`{}`'s banner must make exactly one claim about its role: {line:?}",
                backend.name()
            );
            assert_eq!(
                claims_default,
                backend == DEFAULT_MERGE_BACKEND,
                "`{}`'s banner and DEFAULT_MERGE_BACKEND (`{}`) disagree: {line:?}",
                backend.name(),
                DEFAULT_MERGE_BACKEND.name()
            );
        }
    }

    /// Every branch of [`merge_banner_for`], including the two the constant
    /// does not currently select.
    ///
    /// Exercising only the live branch would report a pass for two strings
    /// nobody had read -- and those two are exactly the ones that go live on
    /// the day the default moves, which is the day nobody wants to discover
    /// them.
    #[test]
    fn all_four_banner_strings_are_distinct_and_self_consistent() {
        let mut seen = Vec::new();
        for backend in [MergeBackend::Estimator, MergeBackend::Pyramid] {
            for is_default in [true, false] {
                let line = merge_banner_for(backend, is_default);
                assert_eq!(
                    line.contains("THE DEFAULT PATH"),
                    is_default,
                    "`{}` is_default={is_default}: {line:?}",
                    backend.name()
                );
                assert_eq!(
                    line.contains("NOT the default"),
                    !is_default,
                    "`{}` is_default={is_default}: {line:?}",
                    backend.name()
                );
                assert!(
                    line.contains(backend.name()),
                    "`{}` is_default={is_default} does not name its backend: {line:?}",
                    backend.name()
                );
                seen.push(line);
            }
        }
        seen.sort_unstable();
        let before = seen.len();
        seen.dedup();
        assert_eq!(before, seen.len(), "two banner branches share one string");
    }

    /// The two lines this build actually prints, pinned.
    ///
    /// Deriving the role from the constant rewrote copy that a large body of
    /// logs and harness output already contains, so it had to change no bytes
    /// on the path that ships. Pinned against an explicit `is_default` rather
    /// than against the constant, so it stays a statement about the strings
    /// instead of quietly becoming vacuous the day the default moves.
    #[test]
    fn the_shipping_banner_bytes_are_unchanged_by_deriving_the_role() {
        assert_eq!(
            merge_banner_for(MergeBackend::Estimator, true),
            "strehl stack -- regularised winner + noise-gated average (THE DEFAULT PATH, an estimator)"
        );
        assert_eq!(
            merge_banner_for(MergeBackend::Pyramid, false),
            "strehl stack -- LAPLACIAN MULTI-BAND MERGE (--merge pyramid; reachable, NOT the default)"
        );
    }

    /// `MergeBackend::parse` decides which merge a user gets, and had no test
    /// of any kind -- nothing in CI would have caught a regression in it.
    #[test]
    fn merge_backend_parse_accepts_every_documented_spelling() {
        for v in ["pyramid", "bands", "blend", "PYRAMID", "  Pyramid  "] {
            assert_eq!(
                MergeBackend::parse(v).unwrap(),
                MergeBackend::Pyramid,
                "{v:?}"
            );
        }
        for v in ["estimator", "merge", "legacy", "ESTIMATOR", "  Legacy  "] {
            assert_eq!(
                MergeBackend::parse(v).unwrap(),
                MergeBackend::Estimator,
                "{v:?}"
            );
        }
    }

    /// An unrecognised spelling is an error and never a backend by accident --
    /// the rule `--photometric` follows, for the same reason: a merge that
    /// silently fell back is indistinguishable, from the terminal, from one
    /// that did what was asked.
    ///
    /// The empty and whitespace cases are here deliberately. `parse` refuses
    /// them; `stated_merge_backend` never asks it about them, because its
    /// `!v.trim().is_empty()` guard routes them to "no opinion" first. That
    /// asymmetry is a property of the resolver, not of the parser, and this
    /// test pins which of the two owns it.
    #[test]
    fn merge_backend_parse_refuses_unknown_spellings() {
        for v in [
            "banana",
            "",
            "   ",
            "pyramidal",
            "est",
            "0",
            "1",
            "on",
            "off",
        ] {
            let err = MergeBackend::parse(v).unwrap_err().to_string();
            assert!(
                err.contains("unknown merge backend"),
                "{v:?} was not refused as unknown: {err}"
            );
            assert!(
                err.contains("estimator") && err.contains("pyramid"),
                "{v:?}'s refusal does not name both valid values: {err}"
            );
        }
    }

    /// `--pyramid-select`, which had no test.
    #[test]
    fn parse_select_mode_accepts_its_spellings_and_refuses_the_rest() {
        for v in ["soft", "soft-power", "softpower", "SOFT", " Soft "] {
            assert_eq!(
                parse_select_mode(v).unwrap(),
                SelectMode::SoftPower,
                "{v:?}"
            );
        }
        for v in ["hard", "hard-max", "hardmax", "pmax", "HARD"] {
            assert_eq!(parse_select_mode(v).unwrap(), SelectMode::HardMax, "{v:?}");
        }
        for v in ["", "  ", "softest", "max", "hard_max"] {
            let err = parse_select_mode(v).unwrap_err().to_string();
            assert!(
                err.contains("unknown --pyramid-select"),
                "{v:?} was not refused: {err}"
            );
        }
    }

    /// `--pyramid-base`, which had no test.
    #[test]
    fn parse_base_band_accepts_its_spellings_and_refuses_the_rest() {
        for v in ["mean", "MEAN", " Mean "] {
            assert_eq!(parse_base_band(v).unwrap(), BaseBand::Mean, "{v:?}");
        }
        for v in ["weighted", "weighted-from-coarsest", "WEIGHTED"] {
            assert_eq!(
                parse_base_band(v).unwrap(),
                BaseBand::WeightedFromCoarsest,
                "{v:?}"
            );
        }
        for v in ["", "  ", "average", "coarsest", "weight"] {
            let err = parse_base_band(v).unwrap_err().to_string();
            assert!(
                err.contains("unknown --pyramid-base"),
                "{v:?} was not refused: {err}"
            );
        }
    }

    /// What [`choose_merge_backend`] answers when no backend-family flag was
    /// given: the stated backend, or the default. This is the shape the old
    /// `resolve_merge_backend` had, kept as a test helper rather than as a
    /// public function so that the binary has exactly one entry point and this
    /// file gains no unreachable code while removing some.
    fn resolved(flag: Option<&str>) -> Result<MergeBackend> {
        choose_merge_backend(flag, &[], &[]).map(|c| c.backend)
    }

    /// Everything in this module that reads the environment, in one `#[test]`.
    ///
    /// Rust runs tests as threads sharing one process environment, so these
    /// cannot be separate `#[test]`s without becoming order-dependent.
    /// `align_cmd.rs`'s `the_solve_environment_keys_the_cache` serialises its
    /// env-reading assertions the same way and for the same reason.
    ///
    /// Each half ends by clearing its variable and re-asserting the unset
    /// result, so a leaked variable fails here rather than in whichever test
    /// happens to run next. The test runs in a process of its own: other tests
    /// read the whole environment (`optical_restore::trial_setting`).
    #[test]
    fn the_merge_environment_channels_behave() {
        if !crate::test_alone::alone("merge_cmd::tests::the_merge_environment_channels_behave") {
            return;
        }
        // SAFETY: single-threaded within this test; see the doc comment.
        unsafe { std::env::remove_var(MERGE_BACKEND_ENV) };
        unsafe { std::env::remove_var(BAND_WORKERS_ENV) };

        assert_eq!(
            resolved(None).unwrap(),
            DEFAULT_MERGE_BACKEND,
            "an unset {MERGE_BACKEND_ENV} did not give the default"
        );
        for (v, want) in [
            ("pyramid", MergeBackend::Pyramid),
            ("legacy", MergeBackend::Estimator),
        ] {
            unsafe { std::env::set_var(MERGE_BACKEND_ENV, v) };
            assert_eq!(resolved(None).unwrap(), want, "{MERGE_BACKEND_ENV}={v}");
        }
        unsafe { std::env::set_var(MERGE_BACKEND_ENV, "banana") };
        assert!(
            resolved(None).is_err(),
            "an unrecognised {MERGE_BACKEND_ENV} was not an error"
        );
        unsafe { std::env::set_var(MERGE_BACKEND_ENV, "estimator") };
        assert_eq!(
            resolved(Some("pyramid")).unwrap(),
            MergeBackend::Pyramid,
            "--merge did not outrank {MERGE_BACKEND_ENV}"
        );
        // F5. The flag WINNING must not mean the environment goes unread. A
        // malformed STREHL_MERGE is a mistake in the caller's harness whether
        // or not this particular run also passed --merge, and reporting it only
        // when the flag is absent makes the error blink in and out with an
        // unrelated argument. Measured before the fix: this combination exited
        // 0 and ran the estimator without a word about `banana`.
        unsafe { std::env::set_var(MERGE_BACKEND_ENV, "banana") };
        let err = resolved(Some("estimator"))
            .expect_err("a malformed STREHL_MERGE was excused because --merge was present")
            .to_string();
        assert!(
            err.contains("banana"),
            "the refusal does not name the offending environment value: {err}"
        );
        unsafe { std::env::remove_var(MERGE_BACKEND_ENV) };

        // Both spellings of the flag, through the resolver rather than through
        // `parse`, because the resolver is what main.rs actually calls.
        for (v, want) in [
            ("pyramid", MergeBackend::Pyramid),
            ("estimator", MergeBackend::Estimator),
            ("legacy", MergeBackend::Estimator),
        ] {
            assert_eq!(
                resolved(Some(v)).unwrap(),
                want,
                "--merge {v} did not resolve to {want:?}"
            );
        }
        assert!(
            resolved(Some("banana")).is_err(),
            "an unrecognised --merge value was not an error"
        );
        // Empty and whitespace-only are errors in the FLAG channel, where they
        // can only be a typo, and the default in the ENV channel, where they
        // mean an exported-but-cleared variable. Pinned because the two
        // channels genuinely differ and that is easy to "tidy" into a bug.
        for v in ["", "   "] {
            assert!(resolved(Some(v)).is_err(), "--merge {v:?} was not an error");
            unsafe { std::env::set_var(MERGE_BACKEND_ENV, v) };
            assert_eq!(
                resolved(None).unwrap(),
                DEFAULT_MERGE_BACKEND,
                "{MERGE_BACKEND_ENV}={v:?} did not mean `no opinion`"
            );
        }
        unsafe { std::env::remove_var(MERGE_BACKEND_ENV) };
        assert_eq!(
            resolved(None).unwrap(),
            DEFAULT_MERGE_BACKEND,
            "the resolver did not return to its unset value"
        );

        // ---- inference, when and only when the caller stated nothing -------
        let est = ["--gate"];
        let pyr = ["--pyramid-gate"];
        let none: [&str; 0] = [];

        let c = choose_merge_backend(None, &none, &none).unwrap();
        assert_eq!(c.backend, DEFAULT_MERGE_BACKEND, "neither family");
        assert_eq!(c.source, MergeSource::Default);
        assert!(c.why.contains("default"), "{}", c.why);

        let c = choose_merge_backend(None, &est, &none).unwrap();
        assert_eq!(c.backend, MergeBackend::Estimator, "estimator-only family");
        assert_eq!(c.source, MergeSource::Inferred);
        assert!(
            c.why.contains("--gate") && c.why.contains("--merge pyramid"),
            "the inference does not say what decided it or how to override: {}",
            c.why
        );

        let c = choose_merge_backend(None, &none, &pyr).unwrap();
        assert_eq!(c.backend, MergeBackend::Pyramid, "pyramid-only family");
        assert_eq!(c.source, MergeSource::Inferred);
        assert!(
            c.why.contains("--pyramid-gate") && c.why.contains("--merge estimator"),
            "{}",
            c.why
        );

        // Both families and no --merge is genuinely ambiguous. A merge chosen
        // by tie-break is a merge nobody chose.
        let err = choose_merge_backend(None, &est, &pyr)
            .expect_err("both families with no --merge was not refused")
            .to_string();
        assert!(
            err.contains("--gate") && err.contains("--pyramid-gate"),
            "the ambiguity error does not name both offending flags: {err}"
        );

        // A STATED backend outranks inference in both channels. Stating it does
        // NOT suppress the refusal: that is main.rs's table, which sees the
        // same `given` booleans either way.
        let c = choose_merge_backend(Some("pyramid"), &est, &none).unwrap();
        assert_eq!(
            c.backend,
            MergeBackend::Pyramid,
            "--merge did not outrank inference"
        );
        assert_eq!(c.source, MergeSource::Flag);

        unsafe { std::env::set_var(MERGE_BACKEND_ENV, "pyramid") };
        let c = choose_merge_backend(None, &est, &none).unwrap();
        assert_eq!(
            c.backend,
            MergeBackend::Pyramid,
            "{MERGE_BACKEND_ENV} did not outrank inference -- an env var that parses, prints \
             nothing and does nothing is the failure this module refuses to ship"
        );
        assert_eq!(c.source, MergeSource::Env);
        unsafe { std::env::remove_var(MERGE_BACKEND_ENV) };

        let third = MEMORY_BUDGET_BYTES / 3;
        assert_eq!(
            canonical_band_chunks(third, 64),
            3,
            "the canonical reduction count did not follow the memory budget"
        );
        let cores = std::thread::available_parallelism().map_or(1, |n| n.get());
        assert_eq!(
            band_workers(third, 64).unwrap(),
            cores.clamp(3, 64),
            "the unset execution count must use the machine's cores, never fewer than the \
             canonical count, bounded by the frames"
        );
        assert_eq!(
            band_workers(third, 2).unwrap(),
            2,
            "the frame count did not bound the worker count"
        );
        assert_eq!(
            canonical_band_chunks(usize::MAX, 8),
            1,
            "a worker too large to fit must still leave one chunk"
        );
        // Threads do not hold accumulators (chunks run serially), so they are
        // not bounded by the per-worker size; look-ahead memory is bounded
        // separately in `prepare_lookahead`.
        assert_eq!(
            band_workers(usize::MAX, 8).unwrap(),
            cores.min(8),
            "execution threads follow the cores, bounded by the frames"
        );
        assert_eq!(
            band_workers(1, 0).unwrap(),
            1,
            "zero frames must not give zero workers"
        );
        unsafe { std::env::set_var(BAND_WORKERS_ENV, "2") };
        assert_eq!(
            band_workers(third, 64).unwrap(),
            2,
            "{BAND_WORKERS_ENV} did not override the execution-thread count"
        );
        assert_eq!(
            canonical_band_chunks(third, 64),
            3,
            "{BAND_WORKERS_ENV} changed the floating-point reduction partition"
        );
        unsafe { std::env::set_var(BAND_WORKERS_ENV, "999") };
        assert_eq!(
            band_workers(third, 5).unwrap(),
            5,
            "{BAND_WORKERS_ENV} was not clamped to the frame count"
        );
        assert_eq!(
            canonical_band_chunks(third, 5),
            3,
            "a large execution-thread override changed the canonical partition"
        );
        for bad in ["0", "abc", "-1", "2.5"] {
            unsafe { std::env::set_var(BAND_WORKERS_ENV, bad) };
            assert!(
                band_workers(third, 64).is_err(),
                "{BAND_WORKERS_ENV}={bad} was not refused"
            );
        }
        unsafe { std::env::remove_var(BAND_WORKERS_ENV) };
        assert_eq!(
            band_workers(third, 64).unwrap(),
            cores.clamp(3, 64),
            "band_workers did not return to its unset value"
        );

        // The photometric channel, added when its default flipped from `Off`
        // to `On`. What this resolver returns unset IS the product default,
        // and the reason it is asserted by execution rather than by reading is
        // that reading is what failed: the switch registry declared this
        // default `auto` while the code returned `Off`, and nothing caught the
        // disagreement because nothing ran the line.
        unsafe { std::env::remove_var(PHOTOMETRIC_ENV) };
        assert_eq!(
            resolve_photometric_mode(None).unwrap().0,
            DEFAULT_PHOTOMETRIC_MODE,
            "an unset {PHOTOMETRIC_ENV} did not give the default"
        );
        // Deliberately a change-detector, in the spirit of the byte freezes:
        // the default is a shipped product decision backed by a corpus run, so
        // moving it should require editing a test that says so out loud.
        assert_eq!(
            DEFAULT_PHOTOMETRIC_MODE,
            PhotometricMode::On,
            "the shipped photometric default moved; if that was deliberate, the byte-freeze rows \
             and scripts/check-defaults.py both describe it and both must move with it"
        );
        for (v, want) in [
            ("off", PhotometricMode::Off),
            ("on", PhotometricMode::On),
            ("auto", PhotometricMode::Auto),
        ] {
            unsafe { std::env::set_var(PHOTOMETRIC_ENV, v) };
            assert_eq!(
                resolve_photometric_mode(None).unwrap().0,
                want,
                "{PHOTOMETRIC_ENV}={v}"
            );
        }
        unsafe { std::env::set_var(PHOTOMETRIC_ENV, "banana") };
        assert!(
            resolve_photometric_mode(None).is_err(),
            "an unrecognised {PHOTOMETRIC_ENV} was not an error"
        );
        unsafe { std::env::set_var(PHOTOMETRIC_ENV, "on") };
        assert_eq!(
            resolve_photometric_mode(Some("off")).unwrap().0,
            PhotometricMode::Off,
            "--photometric did not outrank {PHOTOMETRIC_ENV}"
        );
        unsafe { std::env::remove_var(PHOTOMETRIC_ENV) };
        assert_eq!(
            resolve_photometric_mode(None).unwrap().0,
            DEFAULT_PHOTOMETRIC_MODE,
            "the resolver did not return to its unset value"
        );

        // PROVENANCE. The banner printed `on (unconditional, as asked)` on
        // THIS branch -- no flag, no environment variable, nothing but the
        // compiled-in default. "As asked" is a claim about the CALLER, and a
        // run banner is the only durable record of what produced an artifact,
        // so emitting it unconditionally makes that record false in exactly
        // the case a later reader cannot reconstruct: when a default did the
        // work. These assertions live inside this test rather than in one of
        // their own because they share `PHOTOMETRIC_ENV` with the block above,
        // and two tests mutating one process-wide variable race.
        unsafe { std::env::remove_var(PHOTOMETRIC_ENV) };
        let (mode, source) = resolve_photometric_mode(None).unwrap();
        assert_eq!(
            mode, DEFAULT_PHOTOMETRIC_MODE,
            "the source-reporting resolver disagreed with the mode-only one \
             about the unset default"
        );
        assert_eq!(
            source,
            SettingSource::Default,
            "nothing named a photometric mode, so the source must be the default"
        );
        assert!(
            !source.asked(),
            "the default branch reported that somebody asked"
        );
        let said = source.describe("--photometric", PHOTOMETRIC_ENV);
        assert!(
            !said.contains("as asked"),
            "the photometric banner still claims consent it never got: {said:?}"
        );

        // The other direction, which is what stops the degenerate "fix" of
        // deleting the phrase everywhere: when somebody DID ask, in either
        // channel, the banner must still say so and must name the channel. A
        // provenance line that reports every run identically has not recorded
        // provenance, it has stopped recording anything.
        unsafe { std::env::set_var(PHOTOMETRIC_ENV, "off") };
        let (_, source) = resolve_photometric_mode(None).unwrap();
        assert_eq!(
            source,
            SettingSource::Env,
            "{PHOTOMETRIC_ENV} carried the mode but was not credited with it"
        );
        let said = source.describe("--photometric", PHOTOMETRIC_ENV);
        assert!(
            source.asked() && said.contains("as asked") && said.contains(PHOTOMETRIC_ENV),
            "an environment-supplied mode must be reported as asked, and must \
             name the variable a reader has to inspect: {said:?}"
        );

        let (_, source) = resolve_photometric_mode(Some("on")).unwrap();
        assert_eq!(
            source,
            SettingSource::Flag,
            "--photometric carried the mode but was not credited with it"
        );
        let said = source.describe("--photometric", PHOTOMETRIC_ENV);
        assert!(
            source.asked() && said.contains("as asked") && said.contains("--photometric"),
            "a flag-supplied mode must be reported as asked, and must name the \
             flag: {said:?}"
        );
        unsafe { std::env::remove_var(PHOTOMETRIC_ENV) };
    }

    /// The estimator refusal, both arms.
    ///
    /// # Why this is one `#[test]` with four assertions rather than four tests
    ///
    /// The same reason as `the_merge_environment_channels_behave`: these read
    /// and write the process environment, which Rust's test harness shares
    /// across threads. Split, they would pass or fail depending on scheduling.
    ///
    /// # What each arm is for
    ///
    /// The project's standing rule is that a metric — or here, a refusal —
    /// shown only inputs it is supposed to reject cannot be distinguished from
    /// one that rejects everything. So:
    ///
    /// 1. **Fires**: estimator + correction configured → `Err`, and the text
    ///    must name the backend that cannot apply it, the backend that can, and
    ///    must say the correction was *not applied*. A user must not be able to
    ///    read it as a warning.
    /// 2. **Negative control, across the backend axis**: pyramid + the *same*
    ///    correction configured → `Ok`. Pyramid is the backend the correction
    ///    is wired into; refusing there would be the refusal firing on a
    ///    correctly-configured render.
    /// 3. **Negative control, across the configuration axis**: estimator +
    ///    `STREHL_DEFECT=off` → `Ok`. This is the arm the brief asked for: the
    ///    estimator still runs normally when no correction is configured.
    /// 4. **Negative control, across the arm axis**: estimator +
    ///    `STREHL_DEFECT_ARM=none` → `Ok`. A map that is loaded but corrects
    ///    nothing drops nothing, so there is nothing to refuse. This arm exists
    ///    because it is the one place the refusal could plausibly be too eager,
    ///    and "configured" is easy to conflate with "would change pixels".
    #[test]
    fn the_estimator_refuses_a_configured_defect_correction_it_cannot_apply() {
        if !crate::test_alone::alone(
            "merge_cmd::tests::the_estimator_refuses_a_configured_defect_correction_it_cannot_apply",
        ) {
            return;
        }
        // SAFETY: single-threaded within this test; see the doc comment.
        unsafe { std::env::remove_var("STREHL_DEFECT") };
        unsafe { std::env::remove_var("STREHL_DEFECT_ARM") };
        unsafe { std::env::remove_var("STREHL_DEFECT_MAP") };

        // 1. Fires. The correction is OFF by default, so the firing arm has to
        //    configure one -- and the two ways of configuring one are `on` and
        //    naming a map, so both are exercised. A refusal that only caught
        //    `STREHL_DEFECT=on` would miss the more likely invocation.
        for (k, v) in [
            ("STREHL_DEFECT", "on"),
            ("STREHL_DEFECT_MAP", "some-map.txt"),
        ] {
            unsafe { std::env::remove_var("STREHL_DEFECT") };
            unsafe { std::env::remove_var("STREHL_DEFECT_MAP") };
            unsafe { std::env::set_var(k, v) };
            let err = preflight_defect_backend_support(MergeBackend::Estimator)
                .expect_err(&format!(
                    "the estimator accepted a correction configured by {k}={v}"
                ))
                .to_string();
            let lower = err.to_ascii_lowercase();
            for needle in ["estimator", "pyramid", "not applied"] {
                assert!(
                    lower.contains(needle),
                    "the refusal for {k}={v} does not contain {needle:?}, so a reader \
                     cannot tell what was dropped or what to run instead: {err}"
                );
            }
            assert!(
                lower.contains("refusing") && lower.contains("not a warning"),
                "the refusal does not say it refused, so it is readable as advice \
                 about a render that nevertheless happened: {err}"
            );
        }
        unsafe { std::env::remove_var("STREHL_DEFECT_MAP") };
        unsafe { std::env::set_var("STREHL_DEFECT", "on") };

        // 2. Negative control across the backend axis.
        preflight_defect_backend_support(MergeBackend::Pyramid).expect(
            "the refusal fired on `pyramid`, which is the backend that DOES apply \
             the correction -- it is refusing a correct configuration",
        );

        // 3. Negative control across the configuration axis. This is also the
        //    DEFAULT, so it is the arm that says an ordinary render is not
        //    disturbed by a feature nobody asked for.
        unsafe { std::env::set_var("STREHL_DEFECT", "off") };
        preflight_defect_backend_support(MergeBackend::Estimator)
            .expect("the estimator was refused with the correction explicitly off");
        unsafe { std::env::remove_var("STREHL_DEFECT") };
        preflight_defect_backend_support(MergeBackend::Estimator)
            .expect("the estimator was refused with NOTHING configured, i.e. by default");

        // 4. Negative control across the arm axis.
        unsafe { std::env::set_var("STREHL_DEFECT", "on") };
        unsafe { std::env::set_var("STREHL_DEFECT_ARM", "none") };
        preflight_defect_backend_support(MergeBackend::Estimator).expect(
            "the estimator was refused for a correction with no arms selected, \
             which would not have changed a pixel",
        );

        // A malformed value must reach the caller as the parse error it is,
        // rather than being swallowed into either verdict. This is the
        // `a_typod_override_errors_rather_than_falling_back_to_the_default`
        // shape, applied at the point the refusal reads the environment.
        unsafe { std::env::set_var("STREHL_DEFECT", "1") };
        let err = preflight_defect_backend_support(MergeBackend::Estimator)
            .expect_err("STREHL_DEFECT=1 was accepted as a setting")
            .to_string();
        assert!(
            err.contains("STREHL_DEFECT") && err.contains("\"1\""),
            "the parse error does not name the variable and the offending value: {err}"
        );

        unsafe { std::env::remove_var("STREHL_DEFECT") };
        unsafe { std::env::remove_var("STREHL_DEFECT_ARM") };
        preflight_defect_backend_support(MergeBackend::Estimator).expect(
            "the environment leaked out of this test: with nothing set the \
             estimator must run",
        );
    }
    /// Every `Develop` handed to a writer must carry the exposure gain.
    ///
    /// This is a WIRING guard, and it exists because the wiring is exactly what
    /// failed. The behavioural claim -- that a commanded exposure reaches the
    /// pixels -- is asserted by
    /// `image_out::tests::an_exposure_request_changes_the_pixels_and_not_only_the_banner`,
    /// which regresses the LSQ slope against the unexposed arm and was
    /// commissioned RED by planting the original defect. That test passes
    /// happily while this file forgets to pass the gain in, because it never
    /// sees this file.
    ///
    /// The defect being guarded: `--exposure` was applied upstream in `norm`
    /// and then divided straight back out by `--srgb`'s auto-tone, whose two
    /// anchors are both linear in the data. MEASURED before the fix: a
    /// commanded 64x span between `--exposure 3` and `--exposure -3` delivered
    /// a regression slope of 1.0000000 with all 98,898,048 samples
    /// bit-identical. The only bytes that moved were the banner inside
    /// `ImageDescription`, which is why a whole-file hash read it as working.
    ///
    /// This COUNTS and PARTITIONS rather than searching. A substring check is
    /// satisfied by any one occurrence, so it would still pass on the day a
    /// third writer is added without the builder -- the same class of blind
    /// spot that let the original defect ship. Requiring the two counts to be
    /// equal makes an unchained site fail loudly.
    #[test]
    fn every_writer_develop_carries_the_exposure_gain() {
        let src = include_str!("merge_cmd.rs");
        // The needles are assembled at runtime so that this test cannot match
        // its OWN source text. Spelled as literals, each needle would occur
        // inside this function and inflate the count it is used to take -- the
        // guard would then pass or fail for reasons having nothing to do with
        // the writers it is watching. A self-counting check is not a check.
        let needle_dev = [".", "develop("].concat();
        let needle_gain = [".", "with_exposure_gain("].concat();
        let developed = src.matches(needle_dev.as_str()).count();
        let carried = src.matches(needle_gain.as_str()).count();
        assert!(
            developed > 0,
            "no develop site was found at all -- this guard has lost its \
             target and is asserting nothing"
        );
        assert_eq!(
            developed, carried,
            "{developed} writer develop site(s) but only {carried} carry the \
             exposure gain builder. An unchained writer silently cancels the \
             commanded exposure -- see docs/research/BUILD-DEFECT.md S14."
        );
    }
}

#[cfg(all(test, feature = "research-lens-warp"))]
#[path = "lens-research-tests.rs"]
mod lens_research_tests;

#[cfg(test)]
#[path = "../../../experiments/rea-a7c2-2026-10-24-v/override-tests.rs"]
mod measured_component_override_tests;

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod green_phase_guide {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-26/green-phase-guide/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod native_pixel_fusion {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
    use super::*;
        "/../../experiments/raw-quality-2026-10-27/native-pixel-fusion/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod reconstruction_restart {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-27/reconstruction-restart/implementation.rs"
    ));
    mod photo_observation {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/raw-quality-2026-10-27/reconstruction-photo-observation/full-adapter.rs"
        ));
    }
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod native_restoration {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-27/native-restoration/implementation.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod dual_tree_cfa {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-27/dual-tree-cfa/implementation.rs"
    ));
    mod full {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/raw-quality-2026-10-27/dual-tree-cfa/full-adapter.rs"
        ));
    }
    mod independent_controls {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/raw-quality-2026-10-27/dual-tree-cfa/controls.rs"
        ));
    }
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod dual_tree_cfa_gpu {
    use super::dual_tree_cfa::*;
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-27/dual-tree-cfa-gpu/bridge.rs"
    ));
    mod full {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/raw-quality-2026-10-27/dual-tree-cfa/full-adapter.rs"
        ));
    }
    mod independent_controls {
        include!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../experiments/raw-quality-2026-10-27/dual-tree-cfa-gpu/controls.rs"
        ));
    }
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
mod joint_cfa_band_residual_baseline {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/raw-quality-2026-10-27/joint-cfa-local-fit/band-residual/baseline-bridge.rs"
    ));
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
#[path = "../../../experiments/raw-quality-2026-10-27/insect-blur-phase/full/render.rs"]
mod insect_blur_phase_render;

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
#[path = "../../../experiments/raw-quality-2026-10-27/weevil-fusion-order/implementation.rs"]
mod weevil_fusion_order;

/// The injected noise model for frames some of which come from a compacted
/// stack (`strehl compact`): their samples carry the quantiser's noise on top
/// of the sensor's, and the model says so. The largest fraction among the
/// frames is used. Any other stack's model is returned unchanged.
fn calibrated_noise(
    noise: strehl_core::noise::NoiseModel,
    paths: &[PathBuf],
) -> strehl_core::noise::NoiseModel {
    use rayon::prelude::*;
    let added = paths
        .par_iter()
        .filter_map(|p| strehl_raw::calibrated_added_variance(p))
        .reduce(|| 0.0f64, f64::max);
    if added > 0.0 {
        eprintln!(
            "noise model     : +{:.1} % variance for compacted frames (stored to within a step of the noise)",
            100.0 * added
        );
        noise.with_added_variance(added as f32)
    } else {
        noise
    }
}

/// Plan X4: the device's counts for every frame staged with a companion
/// since the last read, into each frame's account.
#[cfg(feature = "gpu")]
fn collect_fusion_counts(gpu: &mut strehl_gpu::GpuFold) -> Result<()> {
    let tags = crate::highlight_fusion::pending_tags();
    if tags.is_empty() {
        return Ok(());
    }
    let counts = gpu.fusion_counts(&tags).map_err(|e| anyhow::anyhow!(e))?;
    crate::highlight_fusion::device_counts(&tags, &counts);
    Ok(())
}

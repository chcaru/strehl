//! Per-frame measurement of the pyramid's band-noise floor.
//!
//! # What this replaces and why
//!
//! [`strehl_core::pyramid::BandGain`] measures `beta[k] = E[L_k^2] / sigma_0^2`
//! by pushing **white** noise through the pyramid. That is the noise transfer of
//! a frame whose samples are independent, which describes an *unwarped* frame
//! and nothing else. Every frame the merge actually folds has been resampled
//! onto the reference grid first, so its noise is correlated by the
//! interpolation kernel and its band-0 power is lower than white.
//!
//! BUILD-GATE measured the resulting over-statement at band 0 as
//! `beta_actual / beta_white` in **0.3432 .. 0.9981** across eight
//! representative warps, in **both** gather arms, with every entry below 1.0.
//! At `gate = 2.0` that sets the bar at up to **3.7x** the true noise power
//! instead of the intended 2.0x, so the merge averages pixels that carry real
//! signal.
//!
//! # Why a probe and not a formula
//!
//! The transfer is a *function of sub-pixel warp phase*, not a constant. The
//! plane gather's band-0 floor traces a curve of period one plane-pixel with a
//! minimum of 0.3432; the full-res gather's has period one **full-res** pixel
//! because it is an exact no-op at integer full-res shifts, with minima of
//! 0.5784 -- and **the two curves cross**. A scalar fitted at one phase is
//! wrong by up to 2.91x at another, which is why this module measures rather
//! than corrects.
//!
//! # Why the probe clones the real frame
//!
//! [`Probe::measure`] takes the decoded frame as a *template* and copies
//! everything except its samples: geometry, stride, active window, black and
//! white levels, **white-balance coefficients** and **path**. All four matter.
//!
//! - `wb_coeffs`: [`align_cmd::warp_frame_in_place_fullres`] balances the
//!   mosaic, demosaics it, samples, then un-balances by the *site's own* gain.
//!   Malvar's green at a red site mixes red and green neighbours, so unequal
//!   gains change how much of each channel's noise lands in green.
//! - `path`: the CA profile is resolved from the camera identity and composed
//!   into the transform **per channel**, so the four CFA sites are warped at
//!   four slightly different phases. A probe with a synthetic path would get an
//!   identity profile and the wrong phases.
//!
//! Copying the template rather than reconstructing it means there is no list of
//! fields to keep in step, which is the failure mode a hand-built probe has.

use anyhow::{Context, Result};
use rayon::prelude::*;
use strehl_core::align::{Resampler, Similarity};
use strehl_core::plane::PlaneGeometry;
use strehl_core::pyramid::{LevelSize, Pyramid, Workspace, level_sizes};
use strehl_raw::Frame;

use super::{BAND_PLANE_OFFSETS, PyramidDomain, extract_planes};
use crate::align_cmd::{self, WarpScratch};

/// Probe level above black, in DN. Far enough above the pedestal that the
/// `(data - black).max(0.0)` clamp in `load_frame` never fires -- it is a
/// nonlinearity, and a probe that trips it would measure the clamp.
const PROBE_LEVEL: f64 = 2000.0;

/// Probe photosite noise sigma, in DN. `beta` is a ratio, so the value is
/// arbitrary; BUILD-GATE's C2 control measured it invariant to 0.046% under a
/// 2x amplitude change. 40 DN sits well inside the `PROBE_LEVEL` headroom.
const PROBE_SIGMA: f64 = 40.0;

/// Fraction of each pyramid level trimmed from every side before pooling.
///
/// **Not defensive.** `warp_frame_in_place_*` leaves samples that map outside
/// the source at black, a pedestal-height ring around the frame. BUILD-GATE
/// measured that ring inflating whole-plane variance by **39x** and driving
/// band ratios to a physically impossible 14.19 before it was cropped out. A
/// *fraction* rather than a pixel count because the ring's influence spreads by
/// a few pixels per pyramid level, so a fixed count shrinks faster than the
/// contamination does.
const MARGIN_FRACTION: usize = 8;

/// Minimum pooled samples for a band to be trusted. Below this the estimate is
/// sampling noise and the band falls back to the white value rather than
/// carrying a number nobody measured.
const MIN_SAMPLES: usize = 256;

/// Environment switch. `STREHL_GATE_FLOOR=white` restores the shipping
/// white-noise floor exactly; anything else, including unset, uses the measured
/// per-frame floor.
///
/// The default is the measured floor because the white one is **wrong for every
/// warped frame** -- see the module docs. `white` exists so the two can be run
/// head to head on the same pixels, which is how the movement in the byte
/// freezes was attributed.
pub const GATE_FLOOR_ENV: &str = "STREHL_GATE_FLOOR";

/// Whether the measured per-frame floor is in use.
pub fn enabled() -> bool {
    static CHOICE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CHOICE.get_or_init(|| {
        std::env::var(GATE_FLOOR_ENV)
            .map(|v| !v.eq_ignore_ascii_case("white"))
            .unwrap_or(true)
    })
}

/// Synthetic-probe output work: `rgb` retains the original four-site warp;
/// `green` (default) omits only unused full-resolution R/B outputs.
pub const PROBE_GATHER_ENV: &str = "STREHL_PROBE_GATHER";

pub(super) fn probe_gather_uses_green() -> Result<bool> {
    static CHOICE: std::sync::OnceLock<std::result::Result<bool, String>> =
        std::sync::OnceLock::new();
    match CHOICE.get_or_init(|| match std::env::var(PROBE_GATHER_ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Ok(v) if v.eq_ignore_ascii_case("green") => Ok(true),
        Ok(v) if v.eq_ignore_ascii_case("rgb") => Ok(false),
        other => Err(format!(
            "{PROBE_GATHER_ENV}: expected green or rgb, got {other:?}"
        )),
    }) {
        Ok(value) => Ok(*value),
        Err(message) => anyhow::bail!("{message}"),
    }
}

/// Per-band multiplier on the floor, comma separated, e.g.
/// `STREHL_GATE_FLOOR_SCALE=1,4,4,4,4,4,4`. Unset means no scaling and is a
/// byte-exact no-op.
///
/// This exists because `--pyramid-gate` is a single number by construction and
/// the measurement that motivated the knob wants opposite moves at opposite
/// ends of the pyramid: at band 0 the gate already averages 54.4% of the finest
/// band, while bands 1..6 average 0.0% at the shipping `k` and only reach
/// 8.1/4.7/3.1/1.3/0.0/0.0% at `k=8` -- by which point band 0 is at 97.2% and
/// the fine detail is gone. Scaling `k` per band and scaling the floor per band
/// are the same operation, so this is the cheaper seam: it needs no change to
/// the merge, and the merge's own `is_finite` fallback keeps a shorter list
/// valid.
///
/// Above the certified range the floor is extended with the white value before
/// scaling, because the merge would otherwise fall back to white and the knob
/// would have no authority at exactly the coarse bands it is aimed at. Passing
/// all ones therefore reproduces the unset render exactly, which is the
/// negative control this knob is commissioned with.
pub const GATE_FLOOR_SCALE_ENV: &str = "STREHL_GATE_FLOOR_SCALE";

/// The parsed per-band scale, empty when unset.
fn scale() -> &'static [f32] {
    static CHOICE: std::sync::OnceLock<Vec<f32>> = std::sync::OnceLock::new();
    CHOICE.get_or_init(|| {
        let Ok(raw) = std::env::var(GATE_FLOOR_SCALE_ENV) else {
            return Vec::new();
        };
        let parsed: Vec<f32> = raw
            .split(',')
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(|s| {
                s.parse::<f32>()
                    .unwrap_or_else(|_| panic!("{GATE_FLOOR_SCALE_ENV}: {s:?} is not a number"))
            })
            .collect();
        assert!(
            parsed.iter().all(|v| v.is_finite() && *v > 0.0),
            "{GATE_FLOOR_SCALE_ENV}: every entry must be finite and positive, got {parsed:?}"
        );
        parsed
    })
}

/// `STREHL_GATE_FLOOR=debug` additionally reports every frame's measured floor
/// against the white model it replaces.
///
/// Deliberately a value of the *same* variable rather than a second one: a
/// separate debug switch can be set while the feature is off, and would then
/// print a floor the merge is not using.
fn debug() -> bool {
    static CHOICE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *CHOICE.get_or_init(|| {
        std::env::var(GATE_FLOOR_ENV)
            .map(|v| v.eq_ignore_ascii_case("debug"))
            .unwrap_or(false)
    })
}

/// Reusable buffers for [`Probe::measure`].
pub(super) struct Probe {
    domain: PyramidDomain,
    planes: Vec<Vec<f32>>,
    luma: Vec<f32>,
    /// The pyramid's workspace and the pyramid, made with `planes` and `luma`
    /// at the first measurement ([`Self::make_room`]).
    work: Option<(Workspace, Pyramid)>,
    sizes: Vec<LevelSize>,
    beta: Vec<f32>,
    /// The previous probe frame, kept so its sample allocation is reused.
    recycled: Option<Frame>,
}

/// `template.clone()`, reusing `recycled`'s sample allocation.
///
/// Every field is named, with no `..` rest pattern, so a field added to
/// `Frame` fails to compile here rather than silently missing from the probe:
/// the property the module docs ask of copying the template. The samples are
/// copied too, so the probe's buffer is the template's byte for byte before
/// the noise fill, exactly as a clone. What it saves is a fresh 66 MB
/// allocation per frame and the page faults that came with it.
fn clone_frame_reusing(template: &Frame, recycled: Option<Frame>) -> Frame {
    let mut data = recycled.map(|f| f.data).unwrap_or_default();
    data.resize(template.data.len(), 0);
    data.par_chunks_mut(1 << 16)
        .zip(template.data.par_chunks(1 << 16))
        .for_each(|(d, s)| d.copy_from_slice(s));
    let Frame {
        data: _,
        stride,
        buffer_height,
        active,
        levels,
        iso,
        wb_coeffs,
        xyz_to_cam_rgbe,
        color_matrices,
        camera,
        path,
    } = template;
    Frame {
        data,
        stride: *stride,
        buffer_height: *buffer_height,
        active: *active,
        levels: *levels,
        iso: *iso,
        wb_coeffs: *wb_coeffs,
        xyz_to_cam_rgbe: *xyz_to_cam_rgbe,
        color_matrices: color_matrices.clone(),
        camera: camera.clone(),
        path: path.clone(),
    }
}

impl Probe {
    pub(super) fn new(domain: PyramidDomain, bands: usize) -> Self {
        let geom = domain.analysis();
        let sizes = level_sizes(geom.width, geom.height, bands);
        Self {
            domain,
            planes: Vec::new(),
            luma: Vec::new(),
            work: None,
            beta: Vec::new(),
            sizes,
            recycled: None,
        }
    }

    /// The buffers a measurement on the processor needs, made at the first
    /// one: 6.3 floats a site (0.38 GB at 61 MP). A device that prepares the
    /// frames measures the floor itself ([`Self::external_request`]) and
    /// never asks for them, nor does a worker whose frames are prepared in
    /// slots of their own; both used to reserve them for the whole fold.
    fn make_room(&mut self) {
        if self.work.is_none() {
            let px = self.sizes[0].pixels();
            self.planes = (0..2).map(|_| vec![0.0f32; px]).collect();
            self.luma = vec![0.0f32; px];
            self.work = Some((Workspace::new(&self.sizes), Pyramid::zeros(&self.sizes)));
        }
    }

    /// The pyramid of the last measurement on the processor.
    fn pyramid(&self) -> &Pyramid {
        &self.work.as_ref().expect("a measurement made room").1
    }

    /// Discard the last measurement.
    ///
    /// **Load-bearing.** A frame that is not warped never calls
    /// [`measure`](Self::measure), so without this the probe would still be
    /// holding the *previous* frame's floor and the merge would gate an
    /// unwarped frame at some other frame's phase. Called unconditionally
    /// before each fold, so the invariant is "a floor is only ever this frame's
    /// floor" rather than "every caller remembers".
    pub(super) fn invalidate(&mut self) {
        self.beta.clear();
    }

    /// Measure this frame's band-noise floor: `beta[k]` for the warp `t`, on the
    /// same grid and through the same operators the merge itself uses.
    ///
    /// `template` supplies every frame parameter except the samples -- see the
    /// module docs for why each one matters. `index` seeds the noise, so the
    /// result is a deterministic function of the inputs and the render stays
    /// byte-reproducible.
    ///
    /// Returns the Laplacian bands only. The base band is never gated.
    pub(super) fn measure(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
    ) -> Result<&[f32]> {
        self.measure_impl(
            template,
            index,
            t,
            resampler,
            scratch,
            #[cfg(feature = "research-lens-warp")]
            None,
        )
    }

    #[cfg(feature = "research-lens-warp")]
    pub(super) fn measure_research(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
        pull: &crate::lens_research::FramePull,
    ) -> Result<&[f32]> {
        self.measure_impl(template, index, t, resampler, scratch, Some(pull))
    }

    #[cfg(all(test, feature = "research-lens-warp"))]
    #[allow(clippy::too_many_arguments)]
    pub(super) fn measure_research_with_gather(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
        pull: &crate::lens_research::FramePull,
        greens_only: bool,
    ) -> Result<&[f32]> {
        self.run_gather_impl(
            template,
            index,
            t,
            resampler,
            scratch,
            Some(pull),
            greens_only,
        )?;
        self.apply_scale();
        Ok(&self.beta)
    }

    #[allow(clippy::too_many_arguments)]
    fn measure_impl(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
        #[cfg(feature = "research-lens-warp")] lens_pull: Option<&crate::lens_research::FramePull>,
    ) -> Result<&[f32]> {
        self.run_impl(
            template,
            index,
            t,
            resampler,
            scratch,
            #[cfg(feature = "research-lens-warp")]
            lens_pull,
        )?;
        if debug() {
            // The commissioning null, run on the REAL frame with its real white
            // balance and its real CA profile, because those are exactly the
            // parameters a synthetic probe gets wrong.
            //
            // At the identity the full-res gather samples
            // `2*T(px + dx*0.5, py + dy*0.5) = 2px + dx`, an integer;
            // Catmull-Rom is interpolating and Malvar returns `known` at a
            // site's own channel, so the warp is an exact no-op and the floor
            // must come back at the white value. Any drift is the probe's, not
            // the warp's, and it is measured here rather than assumed.
            let got = self.beta.clone();
            self.run(template, index, Similarity::IDENTITY, resampler, scratch)?;
            let white = strehl_core::pyramid::BandGain::measure(self.sizes.len() - 1);
            let worst = self
                .beta
                .iter()
                .enumerate()
                .map(|(k, b)| (b / white.beta(k) - 1.0).abs())
                .fold(0.0f32, f32::max);
            eprintln!(
                "  gate floor: NULL frame {index:>3} identity warp  b0={:.4} ({:.4}x white)  \
                 worst band {:+.3}%  {}",
                self.beta[0],
                self.beta[0] / white.beta(0),
                100.0 * worst,
                if worst < 0.02 { "PASS" } else { "FAIL" }
            );
            self.beta = got;
        }
        self.apply_scale();
        Ok(&self.beta)
    }

    fn run(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
    ) -> Result<()> {
        self.run_impl(
            template,
            index,
            t,
            resampler,
            scratch,
            #[cfg(feature = "research-lens-warp")]
            None,
        )
    }

    #[allow(clippy::too_many_arguments)]
    fn run_impl(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
        #[cfg(feature = "research-lens-warp")] lens_pull: Option<&crate::lens_research::FramePull>,
    ) -> Result<()> {
        self.run_gather_impl(
            template,
            index,
            t,
            resampler,
            scratch,
            #[cfg(feature = "research-lens-warp")]
            lens_pull,
            probe_gather_uses_green()?,
        )
    }

    #[allow(clippy::too_many_arguments)]
    fn run_gather_impl(
        &mut self,
        template: &Frame,
        index: usize,
        t: Similarity,
        resampler: Resampler,
        scratch: &mut WarpScratch,
        #[cfg(feature = "research-lens-warp")] lens_pull: Option<&crate::lens_research::FramePull>,
        greens_only: bool,
    ) -> Result<()> {
        #[cfg(feature = "native-direct-planes")]
        let direct_mode = align_cmd::direct_plane_mode()?;
        #[cfg(feature = "native-direct-planes")]
        let direct_consumed =
            direct_mode != align_cmd::DirectPlaneMode::Off && align_cmd::fullres_gather_enabled();
        #[cfg(not(feature = "native-direct-planes"))]
        let direct_consumed = false;
        self.make_room();
        let mut probe = clone_frame_reusing(template, self.recycled.take());
        let black = f64::from(template.levels.black);
        fill_probe_noise(
            &mut probe,
            self.domain.full,
            black + PROBE_LEVEL,
            PROBE_SIGMA,
            index,
        )?;

        #[cfg(feature = "native-direct-planes")]
        if direct_consumed {
            if greens_only {
                align_cmd::warp_frame_fullres_into_planes::<true>(
                    &mut probe,
                    t,
                    self.domain.full,
                    resampler,
                    scratch,
                    self.domain.rect,
                    &BAND_PLANE_OFFSETS[1..3],
                    &mut self.planes,
                    direct_mode,
                )
            } else {
                align_cmd::warp_frame_fullres_into_planes::<false>(
                    &mut probe,
                    t,
                    self.domain.full,
                    resampler,
                    scratch,
                    self.domain.rect,
                    &BAND_PLANE_OFFSETS[1..3],
                    &mut self.planes,
                    direct_mode,
                )
            }
            .context("gathering the direct noise-probe planes")?;
            #[cfg(test)]
            align_cmd::direct_plane_probe_hit();
        }
        #[cfg(feature = "research-lens-warp")]
        anyhow::ensure!(
            !(direct_consumed && lens_pull.is_some()),
            "research lens probe refuses direct-plane dispatch"
        );
        if !direct_consumed {
            #[cfg(feature = "research-lens-warp")]
            let research_consumed = if let Some(pull) = lens_pull {
                if greens_only {
                    align_cmd::warp_frame_lens_research::<true>(
                        &mut probe,
                        t,
                        self.domain.full,
                        resampler,
                        scratch,
                        pull,
                    )?;
                } else {
                    align_cmd::warp_frame_lens_research::<false>(
                        &mut probe,
                        t,
                        self.domain.full,
                        resampler,
                        scratch,
                        pull,
                    )?;
                }
                true
            } else {
                false
            };
            #[cfg(not(feature = "research-lens-warp"))]
            let research_consumed = false;
            if !research_consumed {
                if greens_only {
                    align_cmd::warp_probe_greens_in_place(
                        &mut probe,
                        t,
                        self.domain.full,
                        resampler,
                        scratch,
                    )
                } else {
                    align_cmd::warp_frame_in_place(
                        &mut probe,
                        t,
                        self.domain.full,
                        resampler,
                        scratch,
                    )
                    .map(|_| ())
                }
                .context("warping the noise probe for the band-noise floor")?;
            }
        }

        // Deinterleave the two green phases exactly as `load_frame` does, and
        // form the same `L = (G1 + G2) / 2`. Only the greens: the selection
        // runs on green luma, so that is the plane whose noise the gate models.
        let blackf = template.levels.black;
        if !direct_consumed {
            extract_planes(
                &probe.data,
                probe.stride,
                probe.active.x,
                probe.active.y,
                blackf,
                self.domain,
                &BAND_PLANE_OFFSETS[1..3],
                &mut self.planes,
            )
            .context("extracting the compact gate-floor luma domain")?;
        }
        self.recycled = Some(probe);
        let (g1, g2) = (&self.planes[0], &self.planes[1]);
        self.luma
            .par_iter_mut()
            .zip(g1.par_iter().zip(g2.par_iter()))
            .for_each(|(l, (a, b))| *l = 0.5 * (*a + *b));

        // Zero-mean the field before the pyramid.
        //
        // `BandGain::measure` builds its white probe zero-mean, so a probe
        // carrying the pedestal is not measuring the same thing. A constant is
        // invisible to a Laplacian band *in the interior* but not at the
        // boundary, where the pyramid's edge handling turns it into real band
        // power -- and at the coarsest levels the boundary is most of the
        // image. Measured, before this line existed: the identity null returned
        // 0.9998x white at band 0 and **12.6x** at band 6, on a warp that is an
        // exact no-op. The floor is a statement about fluctuations; the
        // pedestal is not one of them.
        let mean =
            (self.luma.iter().map(|v| f64::from(*v)).sum::<f64>() / self.luma.len() as f64) as f32;
        self.luma.par_iter_mut().for_each(|v| *v -= mean);

        // The denominator. Green luma is the mean of two independent greens, so
        // its pre-warp variance is `sigma^2 / 2` exactly. Taken analytically and
        // not measured, because a measured denominator would carry the same
        // black-border contamination the numerator is cropped to avoid.
        let (ws, pyr) = self.work.as_mut().expect("made above");
        pyr.build(&self.luma, ws);
        self.beta_from_pyramid(index, t);
        Ok(())
    }

    /// What a device must measure for frame `index`'s floor: the noise fill
    /// [`Self::measure`] would write into a copy of the frame (seed, level and
    /// sigma for its active complete quads; the device builds the probe from
    /// the frame itself, as the CPU does), and the `[level, x, y, w, h]`
    /// interiors whose [`square_sum`] it must return. Changes no state, so a
    /// later frame's request may be issued before an earlier one is accepted.
    #[cfg(feature = "gpu")]
    pub(super) fn external_request(
        &self,
        black: f64,
        index: usize,
    ) -> Result<(ProbeFill, Vec<[usize; 5]>)> {
        anyhow::ensure!(!debug(), "the probe's debug null runs on the CPU only");
        // The fill mode cannot change the noise (rows are seeded so the
        // parallel fill equals the serial one), but a malformed setting is
        // refused here as the CPU refuses it.
        match std::env::var(PROBE_FILL_ENV) {
            Ok(raw) => parse_fill_mode(Some(&raw))?,
            Err(std::env::VarError::NotPresent) => parse_fill_mode(None)?,
            Err(error) => return Err(error).context(PROBE_FILL_ENV),
        };
        let fill = ProbeFill {
            seed: noise_seed(index),
            level: black + PROBE_LEVEL,
            sigma: PROBE_SIGMA,
        };
        let rects = (0..self.certified())
            .filter_map(|k| interior(self.sizes[k]).map(|[x, y, w, h]| [k, x, y, w, h]))
            .collect();
        Ok((fill, rects))
    }

    /// Take a device's answer to [`Self::external_request`]: one sum per
    /// requested interior, in order. Sets and returns the floor; the device
    /// keeps the probe's bands for the ensemble null ([`Self::null_floor`]).
    #[cfg(feature = "gpu")]
    pub(super) fn external_accept(&mut self, rects: &[[usize; 5]], sums: &[f64]) -> Result<&[f32]> {
        anyhow::ensure!(
            sums.len() == rects.len(),
            "the device probe returned the wrong shape"
        );
        let mut per_band = vec![None; self.certified()];
        for (r, s) in rects.iter().zip(sums) {
            per_band[r[0]] = Some(*s);
        }
        self.beta_from_sums(&per_band);
        self.apply_scale();
        Ok(&self.beta)
    }
    /// Bands the probe certifies.
    ///
    /// Correct only the bands this probe can certify, and only where the
    /// effect is bigger than the probe's own error.
    ///
    /// Two measurements set this bound, both from the identity null on real
    /// frames -- a warp that is an exact no-op, so every band must come back
    /// at the white value:
    ///
    /// ```text
    ///   band          0       1       2       3   |     4       5       6
    ///   null      1.0000  0.999   0.995   1.003   | 1.031   1.021   12.6
    ///   warped    1.149   0.944   1.002   1.028   | 1.022   1.037    ~1.0
    /// ```
    ///
    /// Bands 0..3 are certified to within 0.5% and carry a real effect at
    /// band 0 (+14.9%) and band 1 (-5.6%). At bands 4 and 5 the null's own
    /// error (+3.1%, +2.1%) is the same size as the difference the warp
    /// makes there, so a correction would be reporting the instrument. Band
    /// 6 is the truncation seam described above.
    ///
    /// Expressed as a count rather than a hard index so a sensor whose
    /// pyramid is shallower keeps a valid slice; `add_frame_with_gain` falls
    /// back to white beyond the end.
    fn certified(&self) -> usize {
        const CERTIFIED_BANDS: usize = 4;
        CERTIFIED_BANDS.min(self.sizes.len().saturating_sub(2))
    }

    /// The floor from the built probe pyramid: the tail of `run_gather_impl`.
    fn beta_from_pyramid(&mut self, index: usize, t: Similarity) {
        let sums: Vec<Option<f64>> = (0..self.certified())
            .map(|k| {
                let sz = self.sizes[k];
                interior(sz).map(|r| square_sum(self.pyramid().level(k), sz.width, r))
            })
            .collect();
        self.beta_from_sums(&sums);
        if debug() {
            self.report(index, t);
        }
    }

    /// The floor from each certified band's interior [`square_sum`], `None`
    /// where the band has no interior.
    fn beta_from_sums(&mut self, sums: &[Option<f64>]) {
        let sigma0_sq = PROBE_SIGMA * PROBE_SIGMA * 0.5;
        self.beta.clear();
        for (k, sum) in sums.iter().enumerate() {
            match interior(self.sizes[k]).zip(*sum) {
                Some(([_, _, w, h], s)) => self.beta.push((s / (w * h) as f64 / sigma0_sq) as f32),
                // Too few interior samples at this level to say anything. Left
                // as NaN so the caller's `is_finite` filter drops it back to the
                // white value instead of gating on a number nobody measured.
                None => self.beta.push(f32::NAN),
            }
        }
    }
    /// Apply [`GATE_FLOOR_SCALE_ENV`], extending to every Laplacian band first.
    ///
    /// Called from `measure` rather than `run`, and after the debug block, so
    /// that neither the per-frame `report` nor the identity-warp commissioning
    /// null ever sees a scaled floor. Both of those compare the measured floor
    /// against white to detect *probe* error; a knob applied before them would
    /// be reported as exactly the instrument fault they exist to catch.
    ///
    /// It extends before it scales, so a band above the certified range is
    /// scaled relative to white instead of being left to the merge's white
    /// fallback, where the multiplier would silently do nothing.
    fn apply_scale(&mut self) {
        let s = scale();
        if s.is_empty() {
            return;
        }
        let white = strehl_core::pyramid::BandGain::measure(self.sizes.len() - 1);
        let bands = self.sizes.len().saturating_sub(1);
        while self.beta.len() < bands {
            let k = self.beta.len();
            self.beta.push(white.beta(k));
        }
        for (k, b) in self.beta.iter_mut().enumerate() {
            // A band the probe could not certify stays NaN: the merge drops it
            // back to white, and scaling a number nobody measured would be
            // inventing one.
            if b.is_finite() {
                *b *= s.get(k).copied().unwrap_or(1.0);
            }
        }
    }

    /// Report this frame's measured floor beside the white model it replaces.
    fn report(&self, index: usize, t: Similarity) {
        let white = strehl_core::pyramid::BandGain::measure(self.sizes.len() - 1);
        let p = t.to_params();
        let mut line = format!(
            "  gate floor: frame {index:>3}  d=({:+.4},{:+.4}) g={:+.6} rot={:+.6}  ",
            p.ax, p.ay, p.g, p.rot
        );
        for (k, b) in self.beta.iter().enumerate() {
            let w = white.beta(k);
            line.push_str(&format!("b{k}={:.4}({:.3}x) ", b, b / w));
        }
        eprintln!("{line}");
    }

    /// The floor measured by the last [`measure`](Self::measure) call, Laplacian
    /// bands only. Empty before the first call; `NaN` at a band the probe could
    /// not speak for.
    pub(super) fn last(&self) -> &[f32] {
        &self.beta
    }

    /// The last measurement as a noise-only frame for the ensemble gate's
    /// null: this frame's own warped probe bands (finest first), their floors
    /// (measured where certified, white beyond), and the luma variance the
    /// floors are relative to. `None` before a measurement or after
    /// `invalidate`.
    ///
    /// Every Laplacian band is returned, not only the certified prefix: the
    /// gate's dominance and coherence statistics are ratios, so a band whose
    /// floor is the white value (exactly as the merge itself gates it) still
    /// gives a correctly shaped null.
    pub(super) fn null_frame(&self) -> Option<NullInputs<&[f32]>> {
        let beta = self.null_beta()?;
        Some((
            (0..beta.len()).map(|k| self.pyramid().level(k)).collect(),
            beta,
            (PROBE_SIGMA * PROBE_SIGMA * 0.5) as f32,
        ))
    }

    /// [`Self::null_frame`] after a device measurement, without the bands
    /// (the device holds them): every band's floor and the luma variance.
    #[cfg(feature = "gpu")]
    pub(super) fn null_floor(&self) -> Option<(Vec<f32>, f32)> {
        Some((self.null_beta()?, (PROBE_SIGMA * PROBE_SIGMA * 0.5) as f32))
    }

    /// Every Laplacian band's floor for the null: measured where certified,
    /// white beyond; `None` before a measurement.
    fn null_beta(&self) -> Option<Vec<f32>> {
        let n = self.beta.iter().take_while(|b| b.is_finite()).count();
        (n > 0).then(|| {
            let bands = self.sizes.len() - 1;
            let white = strehl_core::pyramid::BandGain::measure(bands);
            (0..bands)
                .map(|k| if k < n { self.beta[k] } else { white.beta(k) })
                .collect()
        })
    }
}

/// A band's interior `[x, y, w, h]`, the part the floor pools, or `None` if
/// the crop leaves too little.
pub(super) fn interior(sz: LevelSize) -> Option<[usize; 4]> {
    let mx = (sz.width / MARGIN_FRACTION).max(3);
    let my = (sz.height / MARGIN_FRACTION).max(3);
    if sz.width <= 2 * mx || sz.height <= 2 * my {
        return None;
    }
    let (iw, ih) = (sz.width - 2 * mx, sz.height - 2 * my);
    (iw * ih >= MIN_SAMPLES).then_some([mx, my, iw, ih])
}

/// Mean square of a band's interior, or `None` if the crop leaves too little.
#[cfg(test)]
fn pooled_mean_square(level: &[f32], sz: LevelSize) -> Option<f64> {
    let rect = interior(sz)?;
    Some(square_sum(level, sz.width, rect) / (rect[2] * rect[3]) as f64)
}

/// Sum of squares over `rect` of a level `width` samples wide, in f64: each
/// row summed in order, then the row sums in row order.
///
/// The association is fixed, so any IEEE-754 device reproduces the sum bit
/// for bit, rows in parallel; the GPU probe computes it this way too. (Until
/// 2026-11-08 this was one sequential sum over the whole interior, which only
/// the CPU could reproduce. The f32 floor it feeds rounds away the difference
/// except within ~1e-13 of a rounding boundary.)
pub(super) fn square_sum(level: &[f32], width: usize, rect: [usize; 4]) -> f64 {
    let [x, y, w, h] = rect;
    let rows: Vec<f64> = (y..y + h)
        .into_par_iter()
        .map(|r| {
            level[r * width + x..r * width + x + w]
                .iter()
                .fold(0.0f64, |acc, v| acc + f64::from(*v) * f64::from(*v))
        })
        .collect();
    rows.iter().fold(0.0f64, |acc, r| acc + r)
}

/// Select the deterministic execution schedule, never a different noise law.
pub const PROBE_FILL_ENV: &str = "STREHL_PROBE_FILL";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum FillMode {
    Serial,
    Parallel,
}

fn parse_fill_mode(raw: Option<&str>) -> Result<FillMode> {
    match raw {
        None | Some("parallel") => Ok(FillMode::Parallel),
        Some("serial") => Ok(FillMode::Serial),
        _ => anyhow::bail!("{PROBE_FILL_ENV} must be unset, serial, or parallel"),
    }
}

/// A noise-only frame for the ensemble null: per-band data, per-band floors and
/// the luma variance they are relative to.
pub(super) type NullInputs<L> = (Vec<L>, Vec<f32>, f32);

/// The probe's noise, as [`fill_probe_noise`] writes it: SplitMix64 from
/// `seed`, one Box-Muller pair per two sites in active-relative row order,
/// `level + sigma * g` quantised to u16, over the frame's complete quads.
#[cfg(feature = "gpu")]
#[derive(Clone, Copy, Debug)]
pub(super) struct ProbeFill {
    pub seed: u64,
    pub level: f64,
    pub sigma: f64,
}

/// Fill only the complete quads that both gather implementations consume.
/// The RNG advances in active-relative row order, never through unused storage.
/// Using the full geometry (not the analysis Crop) also keeps the probe at a
/// photosite unchanged when only the output domain changes. Odd trailing active
/// sensels are outside the consumer's complete-quad extent and remain untouched.
fn fill_probe_noise(
    frame: &mut Frame,
    full: PlaneGeometry,
    level: f64,
    sigma: f64,
    index: usize,
) -> Result<()> {
    // Resolve once per full fill, before writing; no environment access per row.
    let mode = match std::env::var(PROBE_FILL_ENV) {
        Ok(raw) => parse_fill_mode(Some(&raw))?,
        Err(std::env::VarError::NotPresent) => parse_fill_mode(None)?,
        Err(error) => return Err(error).context(PROBE_FILL_ENV),
    };
    fill_probe_noise_mode(frame, full, level, sigma, index, mode)
}

fn fill_probe_noise_mode(
    frame: &mut Frame,
    full: PlaneGeometry,
    level: f64,
    sigma: f64,
    index: usize,
    mode: FillMode,
) -> Result<()> {
    super::validate_pyramid_frame(frame, full, index)?;
    let (ax, ay) = (frame.active.x, frame.active.y);
    let width = 2 * full.width;
    match mode {
        FillMode::Serial => {
            let sites = frame
                .data
                .chunks_exact_mut(frame.stride)
                .skip(ay)
                .take(2 * full.height)
                .flat_map(|row| row[ax..ax + width].iter_mut());
            fill_noise(sites, level, sigma, index);
        }
        FillMode::Parallel => {
            let seed = noise_seed(index);
            frame
                .data
                .par_chunks_exact_mut(frame.stride)
                .skip(ay)
                .take(2 * full.height)
                .enumerate()
                .for_each(|(row_index, row)| {
                    // A complete-quad row is even: each Box-Muller pair uses
                    // two RNG draws for two sites, with no spare across rows.
                    let draws = (row_index as u64).wrapping_mul(width as u64);
                    let state = seed.wrapping_add(0x9E37_79B9_7F4A_7C15u64.wrapping_mul(draws));
                    fill_noise_from_state(row[ax..ax + width].iter_mut(), level, sigma, state);
                });
        }
    }
    Ok(())
}

/// Fill the destination sequence with `level + N(0, sigma^2)`, quantised to u16
/// as a real frame is.
///
/// Deterministic in `index` alone. A probe seeded from a clock or from thread
/// scheduling would make the gate -- and therefore the merge -- irreproducible,
/// and the byte-freezes would fail for a reason that is not a bug in the merge.
fn fill_noise<'a>(data: impl Iterator<Item = &'a mut u16>, level: f64, sigma: f64, index: usize) {
    fill_noise_from_state(data, level, sigma, noise_seed(index));
}

fn noise_seed(index: usize) -> u64 {
    0x9E37_79B9_7F4A_7C15u64.wrapping_mul(index as u64 + 1) ^ 0x2545_F491_4F6C_DD1D
}

fn fill_noise_from_state<'a>(
    data: impl Iterator<Item = &'a mut u16>,
    level: f64,
    sigma: f64,
    mut s: u64,
) {
    // SplitMix64. Self-contained on purpose: the probe's determinism is a
    // property of this file and should not move if a shared RNG is retuned.
    let mut next = || {
        s = s.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = s;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 40) as u32
    };
    let mut spare: Option<f64> = None;
    for d in data {
        // Box-Muller, both draws used. The transcendentals are the portable
        // ones the device also evaluates, not the C runtime's: over 2^30
        // quantised samples the two gave identical u16 (MEASURED,
        // `portable_math::tests::probe_noise_census`), and with them the probe
        // can be generated on the GPU and match on any platform.
        let g = match spare.take() {
            Some(g) => g,
            None => {
                let k1 = next();
                let (c, s) = strehl_core::portable_math::probe_gaussian_pair(k1, next());
                spare = Some(s);
                c
            }
        };
        *d = (level + sigma * g).round().clamp(0.0, f64::from(u16::MAX)) as u16;
    }
}

#[cfg(test)]
mod m194c_author_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/m194c-probe-layout/author-tests.rs"
    ));
}

#[cfg(test)]
mod m194c_independent_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/m194c-probe-layout/independent-tests.rs"
    ));

    pub(super) fn green_fixture(w: usize, h: usize, layout: usize, k: usize) -> Frame {
        make_frame(w, h, layout, k)
    }

    pub(super) fn variance_warp() -> Similarity {
        warp(1)
    }
    pub(super) fn variance_crop() -> align_cmd::CropRect {
        crop()
    }

    pub(super) fn green_render(
        frames: Vec<Frame>,
        dir: &std::path::Path,
        label: &str,
        cropped: bool,
    ) -> Vec<u8> {
        render(frames, dir, label, cropped, false, false, 0)
    }
}

#[cfg(test)]
mod native_probe_fill_independent_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-probe-fill/independent-tests.rs"
    ));
}

#[cfg(test)]
mod native_green_probe_independent_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-green-probe/independent-tests.rs"
    ));

    pub(super) fn run_for_writeback_controls() {
        independent_green_probe_controls();
    }
}

#[cfg(test)]
mod native_parallel_writeback_independent_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-parallel-writeback/independent-tests.rs"
    ));
}

#[cfg(all(test, feature = "native-direct-planes"))]
mod native_direct_planes_independent_tests {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-direct-planes/independent-tests.rs"
    ));
}

#[cfg(all(test, feature = "native-correction-variance"))]
mod native_correction_variance {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-correction-variance/implementation.rs"
    ));
}

#[cfg(all(test, feature = "native-green-cue"))]
mod native_green_cue_controls {
    include!(concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../../experiments/native-green-cue/independent-controls.rs"
    ));
}

// Reuse the independently commissioned fixture without copying its formulas.
#[cfg(all(test, feature = "native-gpu-gather"))]
pub(crate) fn gpu_fixture(w: usize, h: usize, layout: usize, k: usize) -> Frame {
    m194c_independent_tests::green_fixture(w, h, layout, k)
}
#[cfg(all(test, feature = "native-gpu-gather"))]
pub(crate) fn gpu_warp() -> Similarity {
    m194c_independent_tests::variance_warp()
}

#[cfg(all(
    test,
    feature = "native-direct-planes",
    feature = "native-correction-variance",
    feature = "native-gpu-gather"
))]
include!(concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/../../experiments/boundary-cfa-wavelet/gatefloor-bridge.rs"
));

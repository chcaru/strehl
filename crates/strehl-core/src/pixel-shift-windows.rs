//! Where a four-shot group's members landed, measured from the group's own
//! structure (frontier plan P4 step 2, `STREHL_PIXEL_SHIFT_OFFSETS=windows`).
//!
//! The group check ([`crate::pixel_shift::register`]) fits each member to
//! member 1 by one Lucas-Kanade solve over the central half of the frame. On
//! a dim group with a small subject that solve is dominated by dark ground
//! and fails ("offsets unmeasurable"), or locks on the sensor's fixed pattern
//! and reads every member at (0, 0), while the RAWs carry the offsets plainly
//! (MEASURED on the frontier round's 1 s dense stack: 82 of 121 groups failed
//! so; `rig/memberstack.py` placed all 121 with a spread over windows of
//! 0.027 photosite at the median).
//!
//! This module is that instrument, ported:
//!
//! 1. Each member's CFA is binned 2 x 2 from the active area's origin, black
//!    subtracted: every cell holds one red, two greens and one blue, so the
//!    binned plane has no CFA alternation.
//! 2. On member 1's binned plane, windows of [`WINDOW`] x [`WINDOW`] cells
//!    every [`WINDOW_STEP`] cells, [`WINDOW_INSET`] cells in from the edges,
//!    are scored by fine-detail variance over mean ([`Score::OverMean`]): the
//!    mean square of `b - (four neighbours two cells away) / 4` over the
//!    window's mean. Photon noise alone gives a constant; scene structure
//!    rises above it. A window under the level floor (the noise model's, per
//!    photosite) or with a photosite near white in any member is set aside;
//!    with [`Settings::quarters_lit`] (the plan's settings since the rework)
//!    every quarter of it must clear the floor, lane c3c2's rule. The
//!    [`Settings::windows`] best are kept, none overlapping another.
//! 3. Each member is registered to member 1 on every kept window by
//!    cross-correlation ([`crate::ca_refine::spectrum_shift`]: mean removed,
//!    Hann window, peak refined to 1/400 cell).
//! 4. Estimators ([`Estimator`]). The plan's settings use
//!    [`Estimator::Iterated`] since the rework after review: the block fit
//!    below as the start, then iterated to a vanishing remainder on green
//!    alone, with a stated error per window (its notes say why each piece
//!    is there). Before it, [`Estimator::Block`]:
//!    the group check's own unbinned Lucas-Kanade registration on each
//!    window, not the binned cross-correlation of steps 1 and 3 (kept as
//!    [`Estimator::Binned`]; its windows' choice is unchanged). A
//!    reviewer of lane c3c2 found the binned estimate the noisy one (single
//!    values up to 0.08 photosite from an unbinned estimator that agrees
//!    with itself to 0.007); on the frontier dense stack the block estimate
//!    places 75 of the 82 groups the witness could not, the binned 66
//!    (lane p4a's record). The binned planes sample every two photosites,
//!    and detail above a quarter cycle a photosite aliases there: a
//!    synthetic plant with detail to 0.4 cycles a photosite reads 0.29 off
//!    binned. A third, [`Estimator::Luma`], refines each window's binned
//!    estimate on a colour-blind `[1, 2, 1]` luma at photosite resolution
//!    (`refine`): it reads that plant within 0.002, but its spreads on real
//!    groups are larger than either other's and it places fewer groups.
//!    The review of lane p4a found [`Estimator::Block`] over-reads a
//!    sub-photosite position by up to 10 % on fine detail (0.04-0.06
//!    photosite at 0.4-0.5), states a spread that covered its error 19-55 %
//!    of the time at two spreads, and accepted weak dim texture up to 0.47
//!    photosite off. On the rework sweep's 672 planted groups (six contents,
//!    four exposures, offsets 0 to 0.6, four seeds) the iterated estimator's
//!    accepted errors are 0.0031 photosite rms, at most 0.0193, with no
//!    trend on the offset (signed means within 0.0002 in every tenth of a
//!    photosite); 96 % of held-out errors fall within two stated sigmas.
//! 5. A member's position is, for [`Estimator::Iterated`], the
//!    inverse-variance mean of its windows ([`combine`]: windows further
//!    than five errors from the median set aside), with its stated
//!    uncertainty [`MemberPosition::sigma`]; for the others, the median
//!    over the windows. Its spread is the robust standard deviation over the
//!    windows (1.4826 times the median absolute deviation), per axis. A
//!    position is accepted when at least [`MIN_WINDOWS`] windows are used
//!    (iterated: at least [`MIN_FEW_WINDOWS`] when they agree within their
//!    own errors, [`AGREE_CHI2`], its sigma then widened for how few), the
//!    larger spread is under [`Settings::accept_spread`] and (iterated) the
//!    larger sigma under [`Settings::accept_sigma`]; otherwise
//!    [`MemberPosition::reason`] says which failed.
//!
//! The failing input, met by the round's first version: windows scored by
//! variance over the squared mean ([`Score::OverMeanSquared`]) choose the
//! dark ground, where the sensor's fixed pattern registers at zero shift. It
//! is kept as a setting so the tests can show it failing.
//!
//! Positions are in photosites in the group check's convention: member `k`'s
//! photosite `p + position` sees what member 1's `p` sees.
// `!(x < limit)` is deliberate throughout: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]
use crate::pixel_shift::{CLIP_FRACTION, MemberView};
use rayon::prelude::*;

/// Side of a registration window, binned cells (512 photosites).
pub const WINDOW: usize = crate::ca_refine::SHIFT_TILE;
/// Step between candidate windows, binned cells.
pub const WINDOW_STEP: usize = 128;
/// Candidate windows start this far in from each edge, binned cells.
pub const WINDOW_INSET: usize = 64;
/// Fewest windows an accepted position needs.
pub const MIN_WINDOWS: usize = 5;
/// Fewest windows an iterated position is accepted from when they agree
/// within their own errors ([`AGREE_CHI2`]); below [`MIN_WINDOWS`] its
/// sigma is widened by `sqrt(MIN_WINDOWS / n)`. A small dark subject on a
/// black ground leaves only two to four windows of 512 photosites inside it
/// with every quarter lit (lane p4a's second review: members good to 0.003
/// photosite were refused for fewer than five).
pub const MIN_FEW_WINDOWS: usize = 2;
/// The 95th percentile of chi-squared with 1, 2 and 3 degrees of freedom:
/// fewer than [`MIN_WINDOWS`] windows are accepted only when, on each axis,
/// their squared deviations from the combined position in units of their
/// own standard errors sum to no more than this (n windows, n - 1 degrees).
pub const AGREE_CHI2: [f64; 3] = [3.841, 5.991, 7.815];
/// [`Settings::accept_sigma`] of the plan's settings, photosites.
pub const ACCEPT_SIGMA: f64 = 0.008;
/// The stated uncertainty is `sqrt((SIGMA_SCALE s)^2 + SIGMA_FLOOR^2)`,
/// where `s` is the inverse-variance combination's standard error times
/// its Birge ratio (when over 1). Fitted on planted groups (seeds 0 and 1
/// of the rework sweep, 1,696 values: scale 0.98, floor 0, so the
/// combination's error is used as it is); on the held-out seeds 2 and 3,
/// 96.3 % of 1,698 errors fall within two of it (lane p4a's record).
pub const SIGMA_SCALE: f64 = 1.0;
pub const SIGMA_FLOOR: f64 = 0.0;

/// The uncertainty stated for a position the group check's whole-frame fit
/// measured (`pixel_shift::register`, as the gate uses it), per axis:
/// `sqrt(WITNESS_SIGMA_FLOOR^2 + (WITNESS_SIGMA_SLOPE r)^2)` for a
/// sub-photosite residual `r`. That fit takes one linear step from the
/// nearest whole photosite, whose gain depends on the scene (it over-reads
/// a residual by 2 to 10 %; the review of lane p4a, finding 1), so its
/// error grows with the residual and its own standard error (`Fit::se`,
/// about 0.01 and covering 82 % of errors at two of it) does not state it.
/// Fitted on planted groups (seeds 0 and 1 of the rework sweep, 1,748
/// values); on the held-out seeds 2 and 3, 95.8 % of 1,746 errors fall
/// within two of it (fine detail 92 %, strong colour detail 88 %; lane
/// p4a's record).
pub const WITNESS_SIGMA_FLOOR: f64 = 0.0045;
pub const WITNESS_SIGMA_SLOPE: f64 = 0.07;
/// Structure under which the gate calls a fit unmeasurable (its 0.8).
pub const WITNESS_MEASURABLE: f64 = 0.8;

/// [`WITNESS_SIGMA_FLOOR`]'s model for a whole-frame fit with this
/// residual and structure; `None` when the gate would call it unmeasurable
/// or the residual is not finite.
pub fn witness_sigma(residual: [f64; 2], structure: f64) -> Option<[f64; 2]> {
    (structure > WITNESS_MEASURABLE && residual.iter().all(|r| r.is_finite()))
        .then(|| residual.map(|r| WITNESS_SIGMA_FLOOR.hypot(WITNESS_SIGMA_SLOPE * r)))
}

/// How candidate windows are scored.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Score {
    /// Fine-detail variance over the mean: the instrument.
    OverMean,
    /// Fine-detail variance over the squared mean: the failing input (it
    /// prefers the dark ground). For tests only.
    OverMeanSquared,
}

/// The measurement's settings.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Settings {
    /// Windows kept per group.
    pub windows: usize,
    /// A window whose mean is under this many DN a photosite (black
    /// subtracted) is set aside.
    pub level_floor_dn: f32,
    /// A position is accepted when its larger spread is under this,
    /// photosites.
    pub accept_spread: f64,
    pub score: Score,
    /// How each window registers a member ([`Estimator`]).
    pub estimator: Estimator,
    /// Ask every quarter of a window (not only its whole) to have a mean
    /// at or above the level floor: lane c3c2's rule
    /// (`stillness::placement_windows`), which keeps out a window mostly on
    /// dark ground with a little subject in a corner.
    pub quarters_lit: bool,
    /// A position is accepted only when its stated uncertainty
    /// ([`MemberPosition::sigma`]) is under this on both axes, photosites.
    /// Only [`Estimator::Iterated`] states one; with the others this limit
    /// is not applied.
    pub accept_sigma: f64,
    /// [`Estimator::Iterated`] registers on green alone ([`ITER_GREEN`]);
    /// `false` uses the group check's white-balanced luma of every colour
    /// (for comparison).
    pub green_only: bool,
    /// The block start's fit ([`Estimator::Block`], [`Estimator::Iterated`])
    /// with the gain term (`crate::pixel_shift::gain_normal`; lane qf-gate,
    /// log entry Q13): a member whose light changed by a few per cent keeps
    /// its windows. Off in [`settings`]; the command line sets it from its
    /// switch.
    pub gain_term: bool,
}

/// How a window registers a member against member 1.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Estimator {
    /// Cross-correlation of the 2 x 2 binned planes, as the round's
    /// instrument (`rig/memberstack.py`) did.
    Binned,
    /// The binned estimate refined on a `[1, 2, 1]` luma at photosite
    /// resolution ([`refine`]).
    Luma,
    /// The group check's own registration ([`crate::pixel_shift::Reference`]:
    /// Lucas-Kanade on white-balanced 8 x 8 block luma, no decimation, no
    /// CFA alternation) on the window, search 3, every second position; a
    /// window whose fit's structure is under 0.5 is set aside for that
    /// member. Unbinned, as the stillness probe's `group_placement`
    /// (lane c3c2) measures.
    Block,
    /// [`Estimator::Block`]'s fit as the start, then iterated until the
    /// remainder vanishes ([`iterate`]) on the block luma of green alone
    /// ([`ITER_GREEN`]), lightly smoothed ([`SMOOTH_SIGMA`]): member `k`'s
    /// luma is resampled at the estimate ([`lanczos`], 12 taps, exact to
    /// the fifth moment) and the remainder measured again, with the
    /// members' gain and offset fitted beside it. At the fixed point the remainder is zero, so the one
    /// linear step's gain (its central-difference gradient over-reads a
    /// sub-photosite shift by up to 10 % on fine detail; the attenuation
    /// correction moves it again) no longer enters the position. Each
    /// window's error comes from its own residuals (a sandwich variance
    /// over 64-photosite clusters), and the windows combine by inverse
    /// variance (see the module). The plan's settings since the rework of
    /// lane p4a.
    Iterated,
}

/// The plan's settings: ten windows, every quarter of a window lit,
/// positions accepted under 0.05 photosite of spread and an uncertainty
/// under [`ACCEPT_SIGMA`], the iterated block estimator; the level floor
/// comes from the noise model ([`level_floor_dn`]).
pub const fn settings(level_floor_dn: f32) -> Settings {
    Settings {
        windows: 10,
        level_floor_dn,
        accept_spread: 0.05,
        score: Score::OverMean,
        estimator: Estimator::Iterated,
        quarters_lit: true,
        accept_sigma: ACCEPT_SIGMA,
        green_only: true,
        gain_term: false,
    }
}

/// The lane's first settings (before the review): the one-step block
/// estimator, the whole window's mean floored, no limit on the stated
/// uncertainty. Kept so the tests can show what the rework changed.
pub const fn settings_before_review(level_floor_dn: f32) -> Settings {
    Settings {
        windows: 10,
        level_floor_dn,
        accept_spread: 0.05,
        score: Score::OverMean,
        estimator: Estimator::Block,
        quarters_lit: false,
        accept_sigma: f64::INFINITY,
        green_only: true,
        gain_term: false,
    }
}

/// The level floor for a plane with this read-noise floor and gain: the
/// signal at which the shot noise's variance is ten times the read noise's,
/// so photon noise, not read noise or the fixed pattern, leads. About 44 DN
/// for the A7CR at ISO 100 (1.78 DN^2 read variance, 0.405 DN/e-; the
/// round's instrument used 40).
pub fn level_floor_dn(read_floor_dn: f32, gain_dn_per_e: f32) -> f32 {
    if !(gain_dn_per_e > 0.0) {
        return f32::INFINITY;
    }
    10.0 * read_floor_dn * read_floor_dn / gain_dn_per_e
}

/// One member's position from the windows.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct MemberPosition {
    /// Median over the windows, photosites `[x, y]` (`NaN` without windows).
    pub position: [f64; 2],
    /// Robust standard deviation over the windows, photosites `[x, y]`.
    pub spread: [f64; 2],
    /// The median of the binned estimates alone (whatever the estimator).
    pub binned: [f64; 2],
    /// The member's flux over member 1's, summed over the windows.
    pub gain: f64,
    /// Whether the position is accepted (see the module).
    pub accepted: bool,
    /// Why it is not, when it is not.
    pub reason: Option<&'static str>,
    /// The stated uncertainty (one standard deviation) of `position`,
    /// photosites `[x, y]`: [`Estimator::Iterated`] only (`NaN` otherwise).
    /// Calibrated on planted groups held out from the fit (see the module).
    pub sigma: [f64; 2],
    /// Windows the position was combined from (after outliers are set
    /// aside).
    pub windows_used: usize,
}

/// One member on one window, [`Estimator::Iterated`].
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct WindowFit {
    /// Position, photosites `[x, y]`.
    pub position: [f64; 2],
    /// Its standard error from the window's residuals (sandwich), `[x, y]`.
    pub se: [f64; 2],
    /// Gauss-Newton steps to the fixed point.
    pub steps: usize,
    /// Whether the combination used it (not set aside as an outlier).
    pub used: bool,
}

/// What the windows measured for one group.
#[derive(Clone, Debug, PartialEq)]
pub struct Placement {
    /// Members 2-4.
    pub members: [MemberPosition; 3],
    /// Each kept window's top-left corner in member 1's active area,
    /// photosites `[x, y]`, best first.
    pub windows: Vec<[usize; 2]>,
    /// Mean level of the kept windows, DN a photosite (black subtracted).
    pub level_dn: f64,
    /// Per kept window (the order of `windows`), members 2-4's fits
    /// ([`Estimator::Iterated`]; `None` where a window was set aside for
    /// that member, and empty for the other estimators): what a stillness
    /// trace reads across the frame.
    pub fits: Vec<[Option<WindowFit>; 3]>,
}

impl Placement {
    /// Whether every member's position is accepted.
    pub fn accepted(&self) -> bool {
        self.members.iter().all(|m| m.accepted)
    }
}

/// Black-subtracted sample of `m` at active `(x, y)` (inside the buffer).
#[inline]
fn sample(m: &MemberView<'_>, x: usize, y: usize) -> f32 {
    let (bx, by) = (m.active[0] + x, m.active[1] + y);
    f32::from(m.data[by * m.stride + bx]) - m.black
}

/// The 2 x 2 binned cells of `m` over `[cx, cx + w) x [cy, cy + h)` (cells),
/// row-major; `None` when a photosite in it is near white.
fn bin_window(m: &MemberView<'_>, cx: usize, cy: usize, w: usize, h: usize) -> Option<Vec<f32>> {
    let clip = CLIP_FRACTION * (m.white - m.black);
    let mut out = vec![0f32; w * h];
    for y in 0..h {
        let (y0, y1) = (2 * (cy + y), 2 * (cy + y) + 1);
        for x in 0..w {
            let (x0, x1) = (2 * (cx + x), 2 * (cx + x) + 1);
            let v = [
                sample(m, x0, y0),
                sample(m, x1, y0),
                sample(m, x0, y1),
                sample(m, x1, y1),
            ];
            if v.iter().any(|s| !(*s < clip)) {
                return None;
            }
            out[y * w + x] = v[0] + v[1] + v[2] + v[3];
        }
    }
    Some(out)
}

/// Candidate windows of member 1: `(score, cy, cx, mean cell)`, best first,
/// clipped (in member 1) and dim ones set aside.
fn candidates(m: &MemberView<'_>, s: &Settings) -> Vec<(f64, usize, usize, f64)> {
    let (cw, ch) = (m.active[2] / 2, m.active[3] / 2);
    if cw < WINDOW + 2 * WINDOW_INSET + 1 || ch < WINDOW + 2 * WINDOW_INSET + 1 {
        return Vec::new();
    }
    let clip = CLIP_FRACTION * (m.white - m.black);
    // Block sums over the window grid's blocks of WINDOW_STEP cells: a
    // window is 2 x 2 blocks. Per block row, every cell's binned value,
    // its fine detail and whether it is clipped.
    let ys: Vec<usize> = (WINDOW_INSET..ch - WINDOW - WINDOW_INSET)
        .step_by(WINDOW_STEP)
        .collect();
    let xs: Vec<usize> = (WINDOW_INSET..cw - WINDOW - WINDOW_INSET)
        .step_by(WINDOW_STEP)
        .collect();
    let (bny, bnx) = (ys.len() + 1, xs.len() + 1);
    // Rows of cells needed: the blocks' rows plus two either side.
    let cell = |x: usize, y: usize| -> (f32, bool) {
        let v = [
            sample(m, 2 * x, 2 * y),
            sample(m, 2 * x + 1, 2 * y),
            sample(m, 2 * x, 2 * y + 1),
            sample(m, 2 * x + 1, 2 * y + 1),
        ];
        (v[0] + v[1] + v[2] + v[3], v.iter().any(|s| !(*s < clip)))
    };
    // [sum b, sum hp^2, clipped cells] per block.
    let blocks: Vec<[f64; 3]> = (0..bny * bnx)
        .into_par_iter()
        .map(|i| {
            let (by, bx) = (i / bnx, i % bnx);
            let (y0, x0) = (
                WINDOW_INSET + by * WINDOW_STEP,
                WINDOW_INSET + bx * WINDOW_STEP,
            );
            let (h, w) = (WINDOW_STEP + 4, WINDOW_STEP + 4);
            // Cells of the block with two either side.
            let mut b = vec![0f32; w * h];
            let mut acc = [0f64; 3];
            for yy in 0..h {
                for xx in 0..w {
                    let (v, c) = cell(x0 + xx - 2, y0 + yy - 2);
                    b[yy * w + xx] = v;
                    if c && (2..h - 2).contains(&yy) && (2..w - 2).contains(&xx) {
                        acc[2] += 1.0;
                    }
                }
            }
            for yy in 2..h - 2 {
                for xx in 2..w - 2 {
                    let c = b[yy * w + xx];
                    let hp = c - 0.25
                        * (b[(yy - 2) * w + xx]
                            + b[(yy + 2) * w + xx]
                            + b[yy * w + xx - 2]
                            + b[yy * w + xx + 2]);
                    acc[0] += f64::from(c);
                    acc[1] += f64::from(hp) * f64::from(hp);
                }
            }
            acc
        })
        .collect();
    let floor = 4.0 * f64::from(s.level_floor_dn);
    let n = (WINDOW * WINDOW) as f64;
    let mut out = Vec::new();
    for (j, &cy) in ys.iter().enumerate() {
        for (i, &cx) in xs.iter().enumerate() {
            let mut sum = [0f64; 3];
            // A window is 2 x 2 blocks: its quarters.
            let mut dim_quarter = false;
            for (dy, dx) in [(0, 0), (0, 1), (1, 0), (1, 1)] {
                let b = blocks[(j + dy) * bnx + i + dx];
                for k in 0..3 {
                    sum[k] += b[k];
                }
                let q = b[0] / (WINDOW_STEP * WINDOW_STEP) as f64;
                dim_quarter |= !(q >= floor);
            }
            if sum[2] > 0.0 || (s.quarters_lit && dim_quarter) {
                continue;
            }
            let mean = sum[0] / n;
            if !(mean >= floor) || !(mean > 0.0) {
                continue;
            }
            let var = sum[1] / n;
            let score = match s.score {
                Score::OverMean => var / mean,
                Score::OverMeanSquared => var / (mean * mean),
            };
            out.push((score, cy, cx, mean));
        }
    }
    // Best first; ties in grid order, so the choice is deterministic.
    out.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)).then(a.2.cmp(&b.2)));
    out
}

/// The block estimator's search radius, position step and least structure
/// (as the stillness probe's `group_placement`).
const BLOCK_SEARCH: isize = 3;
const BLOCK_STEP: usize = 2;
const BLOCK_STRUCTURE: f64 = 0.5;

/// Side of the refinement tiles, photosites: a window's four quadrants.
const REFINE: usize = crate::ca_refine::SHIFT_TILE;

/// Registration luma of `m` at active `(x, y)`: samples times `bal` under
/// the 3 x 3 kernel `[1, 2, 1]` x `[1, 2, 1]`. At any CFA parity each
/// colour's weights sum the same (red 4, green 8, blue 4 of 16) and centre
/// on `(x, y)`, so the luma has no CFA alternation and needs no
/// decimation (the engine's block luma, `pixel_shift`, with blocks of one
/// photosite). `refine` uses `bal` = 1: with the data's white balance a
/// frame moved by one photosite read 0.17 photosite off (its samples move
/// to sites of another colour); without it the kernel is colour-blind and
/// the same plant reads exactly.
fn luma(m: &MemberView<'_>, bal: &[f32; 3], x: usize, y: usize) -> f32 {
    const W: [f32; 3] = [1.0, 2.0, 1.0];
    let mut v = 0f32;
    for (j, wy) in W.iter().enumerate() {
        for (i, wx) in W.iter().enumerate() {
            let (px, py) = (x + i - 1, y + j - 1);
            let c = crate::pixel_shift::cfa_colour(px as isize, py as isize);
            v += wx * wy * bal[c] * sample(m, px, py);
        }
    }
    v
}

/// One window's position at photosite resolution: the binned estimate
/// `binned` (photosites) rounded to `o`, then each of the window's four
/// quadrants (`REFINE` photosites, top-left of the window at `origin`)
/// registered on [`luma`] with member `k` read at `o` from member 1, so
/// only the remainder (at most half a photosite) is measured: the
/// window's bias toward zero shift, about 5 % of the shift measured, then
/// costs at most a fortieth of a photosite. The binned planes sample every
/// two photosites, and detail above a quarter cycle a photosite aliases
/// there; this reads every photosite. The mean over the quadrants; `None`
/// where a tile would leave the active area.
fn refine(
    m1: &MemberView<'_>,
    mk: &MemberView<'_>,
    bal: &[f32; 3],
    origin: [usize; 2],
    binned: [f64; 2],
) -> Option<[f64; 2]> {
    if !binned.iter().all(|v| v.is_finite() && v.abs() < 64.0) {
        return None;
    }
    let o = [binned[0].round() as isize, binned[1].round() as isize];
    let (w, h) = (m1.active[2] as isize, m1.active[3] as isize);
    let mut sum = [0f64; 2];
    for q in 0..4 {
        let (x0, y0) = (
            (origin[0] + (q % 2) * REFINE) as isize,
            (origin[1] + (q / 2) * REFINE) as isize,
        );
        let inside = |x: isize, y: isize| {
            x >= 1 && y >= 1 && x + (REFINE as isize) < w && y + (REFINE as isize) < h
        };
        if !inside(x0, y0) || !inside(x0 + o[0], y0 + o[1]) {
            return None;
        }
        let tile = |m: &MemberView<'_>, x0: isize, y0: isize| -> Vec<f32> {
            let mut t = Vec::with_capacity(REFINE * REFINE);
            for y in 0..REFINE {
                for x in 0..REFINE {
                    t.push(luma(m, bal, x0 as usize + x, y0 as usize + y));
                }
            }
            t
        };
        let a = crate::ca_refine::tile_spectrum(&tile(m1, x0, y0));
        let b = crate::ca_refine::tile_spectrum(&tile(mk, x0 + o[0], y0 + o[1]));
        let (sy, sx) = crate::ca_refine::spectrum_shift(&a, &b);
        // Member k read at o: the remainder registers by -(position - o).
        sum[0] += o[0] as f64 - sx;
        sum[1] += o[1] as f64 - sy;
    }
    Some([sum[0] / 4.0, sum[1] / 4.0])
}

/// Block luma of `m` (white balance `bal`) at the integer positions
/// `[x0, x0 + w) x [y0, y0 + h)` (active coordinates), row-major: at each
/// position the 9 x 9 window weighted 1, 2, ..., 2, 1 along each axis from
/// it, the group check's registration luma (`pixel_shift` `Integral::luma`:
/// four 8 x 8 blocks), free of the CFA alternation at any parity.
struct Luma {
    x0: isize,
    y0: isize,
    w: usize,
    v: Vec<f64>,
}

/// Weights of the block luma along one axis.
const LUMA_TAPS: [f64; 9] = [1.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 1.0];

/// Standard deviation of the Gaussian the iterated fit smooths its luma
/// with, photosites, and the half-width of its kernel. The block luma keeps
/// side lobes of up to a fifth of its gain between 0.15 and 0.4 cycles a
/// photosite, where a 12-tap resampler is no longer exact ([`lanczos`]:
/// 0.001 photosite of phase at 0.2 cycles, 0.003 at 0.25), and on green
/// alone ([`ITER_GREEN`]) the green lattice's alias of detail near 0.28
/// cycles lands in those lobes. MEASURED on the planted sweep (lane p4a's
/// rework): unsmoothed, worst accepted error 0.037 photosite; 0.8, 0.022;
/// 1.2, 0.030 and fewer groups placed. The same smoothing on both members
/// leaves the shift unchanged.
const SMOOTH_SIGMA: f64 = 0.8;
const SMOOTH_HALF: isize = 3;

/// The iterated fit registers on green alone (weights red, green, blue).
/// The block luma of every colour picks up colour detail near the CFA's
/// Nyquist frequency (red against blue at 0.4-0.5 cycles a photosite) as
/// a signal near zero frequency whose sign follows the member's parity, so
/// members at odd offsets read it as a shift: MEASURED on planted colour
/// detail, white-balanced luma unsmoothed read accepted members up to 0.044
/// photosite off at stated errors of 0.001. Green's own lattice aliases
/// only detail near (0.5, 0.5) cycles, past the optics' cutoff. Its 9 x 9
/// window weighs green the same at any parity (128 of 256) and centres it.
const ITER_GREEN: [f32; 3] = [0.0, 1.0, 0.0];

impl Luma {
    /// [`Luma::raw`] smoothed by [`SMOOTH_SIGMA`].
    fn new(
        m: &MemberView<'_>,
        bal: &[f32; 3],
        x0: isize,
        y0: isize,
        w: usize,
        h: usize,
    ) -> Option<Self> {
        let r = SMOOTH_HALF;
        let raw = Self::raw(
            m,
            bal,
            x0 - r,
            y0 - r,
            w + 2 * r as usize,
            h + 2 * r as usize,
        )?;
        let mut k = [0f64; 2 * SMOOTH_HALF as usize + 1];
        for (i, v) in k.iter_mut().enumerate() {
            let d = (i as isize - r) as f64;
            *v = (-0.5 * d * d / (SMOOTH_SIGMA * SMOOTH_SIGMA)).exp();
        }
        let s: f64 = k.iter().sum();
        let k = k.map(|v| v / s);
        let rw = raw.w;
        // Horizontal, every raw row; then vertical.
        let hz: Vec<f64> = raw
            .v
            .par_chunks(rw)
            .flat_map_iter(|row| {
                (0..w).map(move |i| k.iter().zip(&row[i..]).map(|(a, b)| a * b).sum::<f64>())
            })
            .collect();
        let mut v = vec![0f64; w * h];
        v.par_chunks_mut(w).enumerate().for_each(|(j, out)| {
            for (i, o) in out.iter_mut().enumerate() {
                *o = k
                    .iter()
                    .enumerate()
                    .map(|(t, a)| a * hz[(j + t) * w + i])
                    .sum();
            }
        });
        Some(Self { x0, y0, w, v })
    }

    /// The block luma, unsmoothed; `None` when a read would leave the
    /// buffer.
    fn raw(
        m: &MemberView<'_>,
        bal: &[f32; 3],
        x0: isize,
        y0: isize,
        w: usize,
        h: usize,
    ) -> Option<Self> {
        let n = LUMA_TAPS.len();
        let (ax, ay) = (m.active[0] as isize + x0, m.active[1] as isize + y0);
        if ax < 0
            || ay < 0
            || ax as usize + w + n > m.stride
            || ay as usize + h + n > m.buffer_height
        {
            return None;
        }
        // Rows of the horizontal pass: h + 8.
        let rows: Vec<Vec<f64>> = (0..h + n - 1)
            .into_par_iter()
            .map(|j| {
                let y = (ay as usize) + j;
                let row = &m.data[y * m.stride..(y + 1) * m.stride];
                let yy = y0 + j as isize;
                let s: Vec<f64> = (0..w + n - 1)
                    .map(|i| {
                        let xx = x0 + i as isize;
                        let c = crate::pixel_shift::cfa_colour(xx, yy);
                        f64::from(bal[c]) * (f64::from(row[ax as usize + i]) - f64::from(m.black))
                    })
                    .collect();
                (0..w)
                    .map(|i| LUMA_TAPS.iter().zip(&s[i..i + n]).map(|(a, b)| a * b).sum())
                    .collect()
            })
            .collect();
        let mut v = vec![0f64; w * h];
        v.par_chunks_mut(w).enumerate().for_each(|(j, out)| {
            for (i, o) in out.iter_mut().enumerate() {
                *o = LUMA_TAPS
                    .iter()
                    .enumerate()
                    .map(|(t, a)| a * rows[j + t][i])
                    .sum();
            }
        });
        Some(Self { x0, y0, w, v })
    }

    #[inline]
    fn at(&self, x: isize, y: isize) -> f64 {
        self.v[(y - self.y0) as usize * self.w + (x - self.x0) as usize]
    }
}

/// Half-width of the Lanczos kernel that resamples member `k`'s luma.
const LANCZOS: isize = 6;
/// Moments of the resampling kernel made exact: the weights reproduce every
/// polynomial up to this degree, so the read has no phase error at low
/// frequencies. A plain normalised Lanczos kernel of half-width 4 reads a
/// slow ramp 0.01 photosite off at a quarter photosite (its first moment
/// is not zero), and the fit's fixed point moved with it: MEASURED, a
/// planted group read 0.005-0.013 photosite toward the nearest whole
/// photosite at errors stated as 0.002. With half-width 6 and moments to 5
/// the phase error is under 0.0001 photosite to 0.15 cycles a photosite
/// and 0.001 at 0.2 (DERIVED from the kernel's response).
const LANCZOS_MOMENTS: usize = 5;

/// The resampling weights for a read at fraction `t` in `[0, 1)` past an
/// integer position, for the taps at `-LANCZOS + 1 ..= LANCZOS`: Lanczos,
/// then the least change that makes moments `0..=LANCZOS_MOMENTS` of the
/// tap offsets from the read exact (one, then zeros).
fn lanczos(t: f64) -> [f64; 2 * LANCZOS as usize] {
    const N: usize = 2 * LANCZOS as usize;
    const M: usize = LANCZOS_MOMENTS + 1;
    let a = LANCZOS as f64;
    let sinc = |x: f64| {
        if x.abs() < 1e-12 {
            1.0
        } else {
            let p = std::f64::consts::PI * x;
            p.sin() / p
        }
    };
    let mut w = [0f64; N];
    let mut d = [0f64; N];
    for (i, wi) in w.iter_mut().enumerate() {
        let off = (i as isize - LANCZOS + 1) as f64;
        d[i] = off - t;
        let x = t - off;
        *wi = if x.abs() < a {
            sinc(x) * sinc(x / a)
        } else {
            0.0
        };
    }
    // Moments A w = target; the least-norm correction A^T (A A^T)^-1 r.
    let row = |k: usize| -> [f64; N] { std::array::from_fn(|i| d[i].powi(k as i32)) };
    let rows: [[f64; N]; M] = std::array::from_fn(row);
    let mut r = [0f64; M];
    for k in 0..M {
        let target = if k == 0 { 1.0 } else { 0.0 };
        r[k] = target - rows[k].iter().zip(&w).map(|(p, q)| p * q).sum::<f64>();
    }
    let aat: [[f64; M]; M] = std::array::from_fn(|i| {
        std::array::from_fn(|j| rows[i].iter().zip(&rows[j]).map(|(p, q)| p * q).sum())
    });
    let Some(c) = solve(aat, r) else {
        return w;
    };
    for (i, wi) in w.iter_mut().enumerate() {
        *wi += (0..M).map(|k| rows[k][i] * c[k]).sum::<f64>();
    }
    w
}

/// Positions a window's fit reads, photosites apart each way.
const ITER_STEP: usize = 2;
/// Side of the clusters behind a window's sandwich variance, in positions
/// (64 photosites: seven luma widths, so clusters are nearly independent).
const CLUSTER: usize = 32;
/// Most Gauss-Newton steps, and the step that counts as converged.
const ITER_MAX: usize = 20;
const ITER_DONE: f64 = 1e-4;
/// Farthest a window's position may be from zero, photosites (the block
/// search's 3 and half a photosite).
const ITER_REACH: f64 = 3.5;

/// Member 1's side of a window's iterated fit: its luma, and at each
/// position (every [`ITER_STEP`]) the luma and its central differences.
struct IterRef {
    roi: [isize; 4],
    /// `[l, gx, gy]` per position, row-major over `nx` x `ny`.
    at: Vec<[f64; 3]>,
    nx: usize,
    ny: usize,
    mean: f64,
}

impl IterRef {
    fn new(m1: &MemberView<'_>, bal: &[f32; 3], roi: [isize; 4]) -> Option<Self> {
        let l = Luma::new(
            m1,
            bal,
            roi[0] - 1,
            roi[1] - 1,
            roi[2] as usize + 2,
            roi[3] as usize + 2,
        )?;
        let (nx, ny) = (
            (roi[2] as usize).div_ceil(ITER_STEP),
            (roi[3] as usize).div_ceil(ITER_STEP),
        );
        let mut at = Vec::with_capacity(nx * ny);
        for j in 0..ny {
            let y = roi[1] + (j * ITER_STEP) as isize;
            for i in 0..nx {
                let x = roi[0] + (i * ITER_STEP) as isize;
                at.push([
                    l.at(x, y),
                    0.5 * (l.at(x + 1, y) - l.at(x - 1, y)),
                    0.5 * (l.at(x, y + 1) - l.at(x, y - 1)),
                ]);
            }
        }
        let mean = at.iter().map(|a| a[0]).sum::<f64>() / at.len().max(1) as f64;
        Some(Self {
            roi,
            at,
            nx,
            ny,
            mean,
        })
    }
}

/// Solve the `N` x `N` system `a x = b` (Gaussian elimination with
/// partial pivoting); `None` when singular.
fn solve<const N: usize>(mut a: [[f64; N]; N], mut b: [f64; N]) -> Option<[f64; N]> {
    for c in 0..N {
        let p = (c..N).max_by(|&i, &j| a[i][c].abs().total_cmp(&a[j][c].abs()))?;
        if !(a[p][c].abs() > 0.0) {
            return None;
        }
        a.swap(c, p);
        b.swap(c, p);
        for r in c + 1..N {
            let f = a[r][c] / a[c][c];
            let (top, rest) = a.split_at_mut(r);
            for (x, p) in rest[0][c..].iter_mut().zip(&top[c][c..]) {
                *x -= f * p;
            }
            b[r] -= f * b[c];
        }
    }
    let mut x = [0f64; N];
    for c in (0..N).rev() {
        let s: f64 = (c + 1..N).map(|k| a[c][k] * x[k]).sum();
        x[c] = (b[c] - s) / a[c][c];
    }
    x.iter().all(|v| v.is_finite()).then_some(x)
}

/// The inverse of an `N` x `N` matrix, column by column.
fn inverse<const N: usize>(a: &[[f64; N]; N]) -> Option<[[f64; N]; N]> {
    let mut inv = [[0f64; N]; N];
    for c in 0..N {
        let mut e = [0f64; N];
        e[c] = 1.0;
        let x = solve(*a, e)?;
        for r in 0..N {
            inv[r][c] = x[r];
        }
    }
    Some(inv)
}

/// Iterate one member's position on one window from `start` (photosites)
/// until the remainder vanishes ([`Estimator::Iterated`]): member `k`'s
/// block luma is read at `p + position` by Lanczos resampling and fitted to
/// member 1's at `p` as `l1 + gx dx + gy dy + a (l1 - mean) + b` over every
/// [`ITER_STEP`]-th position; the position moves by `-(dx, dy)` until that
/// step is under [`ITER_DONE`]. The standard error is the sandwich
/// `H^-1 (sum_c s_c s_c^T) H^-1` over clusters `c` of [`CLUSTER`]
/// positions, `s_c` the cluster's sum of regressor times residual: it holds
/// the noise, its correlation inside a cluster and whatever the model
/// leaves in the window. `None` when the fit does not converge or leaves
/// [`ITER_REACH`].
fn iterate(r: &IterRef, mk: &MemberView<'_>, bal: &[f32; 3], start: [f64; 2]) -> Option<WindowFit> {
    let reach = ITER_REACH.ceil() as isize + LANCZOS + 1;
    let roi = r.roi;
    let lk = Luma::new(
        mk,
        bal,
        roi[0] - reach,
        roi[1] - reach,
        roi[2] as usize + 2 * reach as usize,
        roi[3] as usize + 2 * reach as usize,
    )?;
    let (nx, ny) = (r.nx, r.ny);
    let mut s = start;
    let mut steps = 0;
    // Member k's luma at every position plus `s`.
    let read = |s: [f64; 2]| -> Vec<f64> {
        let (fx, fy) = (s[0].floor(), s[1].floor());
        let (wx, wy) = (lanczos(s[0] - fx), lanczos(s[1] - fy));
        let (ix, iy) = (fx as isize, fy as isize);
        // Horizontal pass at every row the vertical pass reads.
        let y_lo = roi[1] + iy - LANCZOS + 1;
        let rows = (ny - 1) * ITER_STEP + 2 * LANCZOS as usize;
        let h: Vec<f64> = (0..rows)
            .into_par_iter()
            .flat_map_iter(|j| {
                let y = y_lo + j as isize;
                let lk = &lk;
                let wx = &wx;
                (0..nx).map(move |i| {
                    let x = roi[0] + (i * ITER_STEP) as isize + ix - LANCZOS + 1;
                    wx.iter()
                        .enumerate()
                        .map(|(t, w)| w * lk.at(x + t as isize, y))
                        .sum::<f64>()
                })
            })
            .collect();
        (0..ny)
            .into_par_iter()
            .flat_map_iter(|j| {
                let h = &h;
                let wy = &wy;
                (0..nx).map(move |i| {
                    wy.iter()
                        .enumerate()
                        .map(|(t, w)| w * h[(j * ITER_STEP + t) * nx + i])
                        .sum::<f64>()
                })
            })
            .collect()
    };
    let regress = |l: &[f64; 3]| [l[1], l[2], l[0] - r.mean, 1.0];
    loop {
        if !s.iter().all(|v| v.abs() <= ITER_REACH) {
            return None;
        }
        let k = read(s);
        let mut a = [[0f64; 4]; 4];
        let mut b = [0f64; 4];
        for (l, kv) in r.at.iter().zip(&k) {
            let x = regress(l);
            let e = kv - l[0];
            for p in 0..4 {
                b[p] += x[p] * e;
                for q in 0..4 {
                    a[p][q] += x[p] * x[q];
                }
            }
        }
        let theta = solve(a, b)?;
        steps += 1;
        let d = [theta[0], theta[1]];
        let done = d.iter().all(|v| v.abs() < ITER_DONE);
        s = [s[0] - d[0], s[1] - d[1]];
        if done || steps == ITER_MAX {
            if !done {
                return None;
            }
            // The sandwich at the converged fit (residuals of this step).
            let (cx, cy) = (nx.div_ceil(CLUSTER), ny.div_ceil(CLUSTER));
            let mut sc = vec![[0f64; 4]; cx * cy];
            for j in 0..ny {
                for i in 0..nx {
                    let l = &r.at[j * nx + i];
                    let x = regress(l);
                    let e = k[j * nx + i] - l[0];
                    let res = e - (0..4).map(|p| x[p] * theta[p]).sum::<f64>();
                    let c = &mut sc[(j / CLUSTER) * cx + i / CLUSTER];
                    for p in 0..4 {
                        c[p] += x[p] * res;
                    }
                }
            }
            let mut meat = [[0f64; 4]; 4];
            for c in &sc {
                for p in 0..4 {
                    for q in 0..4 {
                        meat[p][q] += c[p] * c[q];
                    }
                }
            }
            let n = sc.len() as f64;
            let inv = inverse(&a)?;
            let var = |p: usize| -> f64 {
                let mut v = 0.0;
                for i in 0..4 {
                    for j in 0..4 {
                        v += inv[p][i] * meat[i][j] * inv[j][p];
                    }
                }
                v * n / (n - 4.0).max(1.0)
            };
            let se = [var(0).max(0.0).sqrt(), var(1).max(0.0).sqrt()];
            return (se.iter().all(|v| v.is_finite()) && s.iter().all(|v| v.is_finite()))
                .then_some(WindowFit {
                    position: s,
                    se,
                    steps,
                    used: false,
                });
        }
    }
}

/// Combine one member's windows on one axis: `(value, standard error)` per
/// window, `used` set on those kept. Inverse-variance mean around the
/// median, setting aside windows more than [`OUTLIER_CHI`] combined errors
/// from it; the standard error is the mean's, times the Birge ratio
/// (`sqrt(chi^2 / (n - 1))`) when that is over one, so windows that
/// disagree beyond their errors widen it. `(mean, error)`.
fn combine(v: &[(f64, f64)], used: &mut [bool]) -> (f64, f64) {
    let mut vals: Vec<f64> = v.iter().map(|p| p.0).collect();
    let med = median(&mut vals);
    let mut dev: Vec<f64> = v.iter().map(|p| (p.0 - med).abs()).collect();
    let mad = 1.4826 * median(&mut dev);
    for (u, (x, se)) in used.iter_mut().zip(v) {
        // Distance in the larger of the window's error and the windows'
        // own scatter, so one window with a tiny error does not set the
        // others aside.
        *u = (x - med).abs() <= OUTLIER_CHI * se.max(mad);
    }
    combine_kept(v, used)
}

/// [`combine`]'s mean and error over the windows marked in `used`.
fn combine_kept(v: &[(f64, f64)], used: &mut [bool]) -> (f64, f64) {
    let (mut sw, mut swx) = (0f64, 0f64);
    for (u, (x, se)) in used.iter().zip(v) {
        if *u {
            let w = 1.0 / (se * se).max(1e-12);
            sw += w;
            swx += w * x;
        }
    }
    let mean = swx / sw;
    let n = used.iter().filter(|u| **u).count();
    let chi2: f64 = used
        .iter()
        .zip(v)
        .filter(|(u, _)| **u)
        .map(|(_, (x, se))| ((x - mean) / se.max(1e-6)).powi(2))
        .sum();
    let birge = if n > 1 {
        (chi2 / (n - 1) as f64).sqrt().max(1.0)
    } else {
        1.0
    };
    (mean, birge / sw.sqrt())
}

/// Windows further than this many errors from the median are set aside
/// ([`combine`]).
const OUTLIER_CHI: f64 = 5.0;

/// One member on one window: its position (`None`: set aside), the binned
/// estimate, the member's and member 1's flux there, and the iterated fit.
type WindowShift = (Option<[f64; 2]>, [f64; 2], f64, f64, Option<WindowFit>);

/// The median of `v` (`NaN` when empty).
fn median(v: &mut [f64]) -> f64 {
    if v.is_empty() {
        return f64::NAN;
    }
    v.sort_by(f64::total_cmp);
    let n = v.len();
    if n % 2 == 1 {
        v[n / 2]
    } else {
        0.5 * (v[n / 2 - 1] + v[n / 2])
    }
}

/// Measure where members 2-4 of `m` landed against member 1 (see the
/// module). Every member must share member 1's active area.
pub fn measure(m: &[MemberView<'_>; 4], s: &Settings) -> Placement {
    let unmeasured = MemberPosition {
        position: [f64::NAN; 2],
        spread: [f64::NAN; 2],
        binned: [f64::NAN; 2],
        gain: f64::NAN,
        accepted: false,
        reason: Some("no window above the level floor and unclipped in every member"),
        sigma: [f64::NAN; 2],
        windows_used: 0,
    };
    let same = m[1..].iter().all(|k| k.active[2..] == m[0].active[2..]);
    let mut chosen: Vec<(usize, usize, f64, Vec<f32>)> = Vec::new();
    if same {
        for (_, cy, cx, mean) in candidates(&m[0], s) {
            if chosen.len() == s.windows {
                break;
            }
            let apart = chosen
                .iter()
                .all(|(y, x, _, _)| cy.abs_diff(*y) >= WINDOW || cx.abs_diff(*x) >= WINDOW);
            if !apart {
                continue;
            }
            // Set aside a window with a photosite near white in any member.
            let Some(a) = bin_window(&m[0], cx, cy, WINDOW, WINDOW) else {
                continue;
            };
            if m[1..]
                .iter()
                .any(|k| bin_window(k, cx, cy, WINDOW, WINDOW).is_none())
            {
                continue;
            }
            chosen.push((cy, cx, mean, a));
        }
    }
    if chosen.is_empty() {
        return Placement {
            members: [unmeasured; 3],
            windows: Vec::new(),
            level_dn: f64::NAN,
            fits: Vec::new(),
        };
    }
    let spectra: Vec<crate::ca_refine::TileSpectrum> = chosen
        .par_iter()
        .map(|(_, _, _, a)| crate::ca_refine::tile_spectrum(a))
        .collect();
    // Every (member, window) pair, in that order.
    let pairs: Vec<(usize, usize)> = (1..4)
        .flat_map(|k| (0..chosen.len()).map(move |w| (k, w)))
        .collect();
    let bal = [1.0f32; 3];
    let block = matches!(s.estimator, Estimator::Block | Estimator::Iterated);
    let iterated = s.estimator == Estimator::Iterated;
    let wb = match (iterated, s.green_only) {
        (true, true) => ITER_GREEN,
        (true, false) => crate::pixel_shift::balance(&m[0]),
        (false, _) => bal,
    };
    // The group check's reference on each window, for the block estimator
    // (and as the iterated one's start).
    let references: Vec<(Option<crate::pixel_shift::Reference>, Option<IterRef>)> = chosen
        .par_iter()
        .map(|(cy, cx, _, _)| {
            let roi = [
                (2 * cx) as isize,
                (2 * cy) as isize,
                (2 * WINDOW) as isize,
                (2 * WINDOW) as isize,
            ];
            (
                block.then(|| {
                    crate::pixel_shift::Reference::new_in(&m[0], BLOCK_SEARCH, roi)
                        .with_gain_term(s.gain_term)
                }),
                if iterated {
                    IterRef::new(&m[0], &wb, roi)
                } else {
                    None
                },
            )
        })
        .collect();
    // Per pair: the window's position (`None`: set aside), the binned one,
    // and the two fluxes.
    let shifts: Vec<WindowShift> = pairs
        .par_iter()
        .map(|&(k, w)| {
            let (cy, cx, _, a) = &chosen[w];
            let b = bin_window(&m[k], *cx, *cy, WINDOW, WINDOW).expect("checked unclipped");
            let (sy, sx) =
                crate::ca_refine::spectrum_shift(&spectra[w], &crate::ca_refine::tile_spectrum(&b));
            let flux = |v: &[f32]| v.iter().map(|x| f64::from(*x)).sum::<f64>();
            // The registering shift moves member k onto member 1; the
            // member's photosite p + o sees member 1's p, so o = -2 shift.
            let binned = [-2.0 * sx, -2.0 * sy];
            let mut iter_fit = None;
            let position = match s.estimator {
                Estimator::Binned => Some(binned),
                Estimator::Luma => {
                    Some(refine(&m[0], &m[k], &bal, [2 * cx, 2 * cy], binned).unwrap_or(binned))
                }
                Estimator::Block | Estimator::Iterated => {
                    let fit = references[w]
                        .0
                        .as_ref()
                        .expect("built for the block estimator")
                        .register(&m[k], BLOCK_STEP);
                    let start = (fit.structure >= BLOCK_STRUCTURE
                        && fit.residual.iter().all(|r| r.is_finite()))
                    .then(|| {
                        [
                            fit.offset.0 as f64 + fit.residual[0],
                            fit.offset.1 as f64 + fit.residual[1],
                        ]
                    });
                    if iterated {
                        iter_fit =
                            start.and_then(|p| iterate(references[w].1.as_ref()?, &m[k], &wb, p));
                        iter_fit.map(|f| f.position)
                    } else {
                        start
                    }
                }
            };
            (position, binned, flux(&b), flux(a), iter_fit)
        })
        .collect();
    // Per window, members 2-4's iterated fits (filled with `used` below).
    let mut fits: Vec<[Option<WindowFit>; 3]> = if iterated {
        (0..chosen.len())
            .map(|w| std::array::from_fn(|i| shifts[i * chosen.len() + w].4))
            .collect()
    } else {
        Vec::new()
    };
    let members: [MemberPosition; 3] = std::array::from_fn(|i| {
        let k = i + 1;
        let mine: Vec<&WindowShift> = pairs
            .iter()
            .zip(&shifts)
            .filter(|((kk, _), _)| *kk == k)
            .map(|(_, s)| s)
            .collect();
        let mut position = [0f64; 2];
        let mut spread = [0f64; 2];
        let mut binned = [0f64; 2];
        let mut sigma = [f64::NAN; 2];
        let mut chi2 = [f64::NAN; 2];
        for a in 0..2 {
            let mut v: Vec<f64> = mine.iter().filter_map(|s| s.0.map(|p| p[a])).collect();
            let med = median(&mut v);
            let mut dev: Vec<f64> = v.iter().map(|x| (x - med).abs()).collect();
            position[a] = med;
            spread[a] = 1.4826 * median(&mut dev);
            binned[a] = median(&mut mine.iter().map(|s| s.1[a]).collect::<Vec<_>>());
        }
        let placed = mine.iter().filter(|s| s.0.is_some()).count();
        let mut windows_used = placed;
        if iterated && placed > 0 {
            // Windows (indices into `fits`) with a fit, and whether each is
            // kept on both axes.
            let idx: Vec<usize> = (0..fits.len()).filter(|&w| fits[w][i].is_some()).collect();
            let mut keep = vec![true; idx.len()];
            for a in 0..2 {
                let v: Vec<(f64, f64)> = idx
                    .iter()
                    .map(|&w| {
                        let f = fits[w][i].expect("filtered");
                        (f.position[a], f.se[a])
                    })
                    .collect();
                let mut used = vec![false; v.len()];
                combine(&v, &mut used);
                for (kp, u) in keep.iter_mut().zip(&used) {
                    *kp &= *u;
                }
            }
            for a in 0..2 {
                let v: Vec<(f64, f64)> = idx
                    .iter()
                    .zip(&keep)
                    .filter(|(_, k)| **k)
                    .map(|(&w, _)| {
                        let f = fits[w][i].expect("filtered");
                        (f.position[a], f.se[a])
                    })
                    .collect();
                if v.is_empty() {
                    position[a] = f64::NAN;
                    continue;
                }
                let mut all = vec![true; v.len()];
                // Kept windows only: no second round of setting aside.
                let (mean, err) = combine_kept(&v, &mut all);
                position[a] = mean;
                sigma[a] = ((SIGMA_SCALE * err).powi(2) + SIGMA_FLOOR * SIGMA_FLOOR).sqrt();
                chi2[a] = v
                    .iter()
                    .map(|(x, se)| ((x - mean) / se.max(1e-6)).powi(2))
                    .sum();
                // Fewer windows than the rule wants: a wider sigma.
                if v.len() < MIN_WINDOWS {
                    sigma[a] *= (MIN_WINDOWS as f64 / v.len() as f64).sqrt();
                }
            }
            for (&w, k) in idx.iter().zip(&keep) {
                if let Some(f) = fits[w][i].as_mut() {
                    f.used = *k;
                }
            }
            windows_used = keep.iter().filter(|k| **k).count();
        }
        let (fk, f1) = mine
            .iter()
            .fold((0f64, 0f64), |(a, b), s| (a + s.2, b + s.3));
        let gain = fk / f1;
        // Iterated: from MIN_FEW_WINDOWS when the windows agree.
        let few = iterated
            && (MIN_FEW_WINDOWS..MIN_WINDOWS).contains(&windows_used)
            && placed >= windows_used;
        let agree = few
            && chi2
                .iter()
                .all(|c| *c <= AGREE_CHI2[(windows_used - 2).min(AGREE_CHI2.len() - 1)]);
        let reason = if few && !agree {
            Some("fewer than five windows registered, and they disagree")
        } else if !few && (placed < MIN_WINDOWS || windows_used < MIN_WINDOWS) {
            Some("fewer than five windows registered")
        } else if !spread.iter().all(|v| *v < s.accept_spread) {
            Some("spread over the windows above the limit")
        } else if !(position.iter().all(|v| v.is_finite()) && gain.is_finite() && gain > 0.0) {
            Some("no finite position or gain")
        } else if iterated && !sigma.iter().all(|v| *v < s.accept_sigma) {
            Some("uncertainty above the limit")
        } else {
            None
        };
        let accepted = reason.is_none();
        MemberPosition {
            position,
            spread,
            binned,
            gain,
            accepted,
            reason,
            sigma,
            windows_used,
        }
    });
    let level_dn = chosen.iter().map(|c| c.2).sum::<f64>() / chosen.len() as f64 / 4.0;
    Placement {
        members,
        windows: chosen.iter().map(|c| [2 * c.1, 2 * c.0]).collect(),
        level_dn,
        fits,
    }
}

#[cfg(test)]
#[path = "pixel-shift-windows-tests.rs"]
mod tests;

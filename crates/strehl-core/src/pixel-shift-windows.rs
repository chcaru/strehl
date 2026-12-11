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
//!    photosite) or with a photosite near white in any member is set aside.
//!    The [`Settings::windows`] best are kept, no two overlapping by more
//!    than half.
//! 3. Each member is registered to member 1 on every kept window by
//!    cross-correlation ([`crate::ca_refine::spectrum_shift`]: mean removed,
//!    Hann window, peak refined to 1/400 cell).
//! 4. Estimators ([`Estimator`]). The plan's settings use [`Estimator::Block`],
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
//! 5. A member's position is the median over the windows; its spread is the
//!    robust standard deviation over the windows (1.4826 times the median
//!    absolute deviation), per axis. A position is accepted when there are at
//!    least [`MIN_WINDOWS`] windows and the larger spread is under
//!    [`Settings::accept_spread`].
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
}

/// The plan's settings: ten windows, positions accepted under 0.05
/// photosite of spread, the unbinned block estimator; the level floor comes
/// from the noise model ([`level_floor_dn`]).
pub const fn settings(level_floor_dn: f32) -> Settings {
    Settings {
        windows: 10,
        level_floor_dn,
        accept_spread: 0.05,
        score: Score::OverMean,
        estimator: Estimator::Block,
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
            for (dy, dx) in [(0, 0), (0, 1), (1, 0), (1, 1)] {
                let b = blocks[(j + dy) * bnx + i + dx];
                for k in 0..3 {
                    sum[k] += b[k];
                }
            }
            if sum[2] > 0.0 {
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

/// One member on one window: its position (`None`: set aside), the binned
/// estimate, and the member's and member 1's flux there.
type WindowShift = (Option<[f64; 2]>, [f64; 2], f64, f64);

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
    // The group check's reference on each window, for the block estimator.
    let references: Vec<Option<crate::pixel_shift::Reference>> = chosen
        .par_iter()
        .map(|(cy, cx, _, _)| {
            (s.estimator == Estimator::Block).then(|| {
                let roi = [
                    (2 * cx) as isize,
                    (2 * cy) as isize,
                    (2 * WINDOW) as isize,
                    (2 * WINDOW) as isize,
                ];
                crate::pixel_shift::Reference::new_in(&m[0], BLOCK_SEARCH, roi)
            })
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
            let position = match s.estimator {
                Estimator::Binned => Some(binned),
                Estimator::Luma => {
                    Some(refine(&m[0], &m[k], &bal, [2 * cx, 2 * cy], binned).unwrap_or(binned))
                }
                Estimator::Block => {
                    let fit = references[w]
                        .as_ref()
                        .expect("built for the block estimator")
                        .register(&m[k], BLOCK_STEP);
                    (fit.structure >= BLOCK_STRUCTURE && fit.residual.iter().all(|r| r.is_finite()))
                        .then(|| {
                            [
                                fit.offset.0 as f64 + fit.residual[0],
                                fit.offset.1 as f64 + fit.residual[1],
                            ]
                        })
                }
            };
            (position, binned, flux(&b), flux(a))
        })
        .collect();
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
        for a in 0..2 {
            let mut v: Vec<f64> = mine.iter().filter_map(|s| s.0.map(|p| p[a])).collect();
            let med = median(&mut v);
            let mut dev: Vec<f64> = v.iter().map(|x| (x - med).abs()).collect();
            position[a] = med;
            spread[a] = 1.4826 * median(&mut dev);
            binned[a] = median(&mut mine.iter().map(|s| s.1[a]).collect::<Vec<_>>());
        }
        let (fk, f1) = mine
            .iter()
            .fold((0f64, 0f64), |(a, b), s| (a + s.2, b + s.3));
        let gain = fk / f1;
        let placed = mine.iter().filter(|s| s.0.is_some()).count();
        let reason = if placed < MIN_WINDOWS {
            Some("fewer than five windows registered")
        } else if !spread.iter().all(|v| *v < s.accept_spread) {
            Some("spread over the windows above the limit")
        } else if !(position.iter().all(|v| v.is_finite()) && gain.is_finite() && gain > 0.0) {
            Some("no finite position or gain")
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
        }
    });
    let level_dn = chosen.iter().map(|c| c.2).sum::<f64>() / chosen.len() as f64 / 4.0;
    Placement {
        members,
        windows: chosen.iter().map(|c| [2 * c.1, 2 * c.0]).collect(),
        level_dn,
    }
}

#[cfg(test)]
#[path = "pixel-shift-windows-tests.rs"]
mod tests;

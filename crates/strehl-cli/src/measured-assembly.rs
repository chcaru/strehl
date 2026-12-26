//! Survey N11 (`STREHL_PIXEL_SHIFT_ASSEMBLY`, default `refused` since
//! 2026-11-29): assemble a pixel-shift group from where its members were
//! measured.
//!
//! The default assembly (`strehl_core::pixel_shift::assemble`) needs the four
//! canonical CFA parities and members that agree within the gate
//! (`pixel_shift_cmd::demotion`); any other group is folded as its member 1
//! alone (a quarter of the light), an incomplete group as its first member,
//! and a sixteen-shot group is not assembled at all. Here every member that
//! the group measurement placed (`pixel_shift::register`: integer offset plus
//! sub-photosite residual, exposure gain) is put where it was measured, and
//! each colour is rebuilt on member 1's photosite grid from every member's
//! samples of that colour:
//!
//! - **Green** by local-linear kernel regression (a Gaussian kernel of
//!   [`Params::sigma_green`] photosites, basis `1, dx, dy`): for a clean
//!   group it is the two near greens corrected to first order by the
//!   neighbours' slope (what `compensate_rows` does from the assembled
//!   channel), and where no green sits near a site it interpolates.
//! - **Red and blue** as colour differences: each red (blue) sample less the
//!   rebuilt green at the sample's measured position, regressed the same way
//!   with the wider [`Params::sigma_colour`], added to the green at the site.
//!   A slipped member or a missing one leaves some sites without their own
//!   red or blue; the colour difference fills them from the neighbours.
//! - **A robustness weight** per member and 32-photosite tile: each member's
//!   greens against the other members' estimate at the same scene point, in
//!   units of the injected model's noise (`chi`), against the median member
//!   of that tile. A member that moved in places (or is placed wrongly)
//!   reads several times the others there and is down-weighted, from 1 at
//!   twice the median to 0 at four times, dilated by one tile. Member 1 keeps
//!   weight 1: the plane is placed (the warp map) by member 1.
//!
//! So a clean four-shot group, one with a member slipped a whole photosite,
//! one that swayed 0.3 px, one with a member missing and a sixteen-shot group
//! are one computation; only the stencils differ.
//!
//! # How the result reaches the merge
//!
//! The rebuilt red, green and blue are written back as a synthetic group in
//! the members' own buffers (storage stays `u16` CFA): four virtual members
//! at the offsets [`OUTPUT_OFFSETS`], gains 1, no residual, such that the
//! default assembly of that group (CPU `measured_rows`, the GPU `assemble`
//! kernel) reads back exactly the rebuilt colours at every site. Green is
//! split over its two virtual samples so that their mean keeps half a DN;
//! red and blue are rounded to whole DN (1/12 DN^2, against the A7CR's
//! 1.78 DN^2 read variance: DERIVED). A colour whose stencil leans on a
//! pinned sample (at the raw container's maximum, highlight fusion's test) is
//! written pinned, so highlight fusion still sees it; a bright sample under
//! the pin is data and is used as such.
//!
//! The plane's noise: each rebuilt green is a linear combination of samples,
//! its variance `sum c^2` single-sample variances. The frame's mean of that,
//! over an assembled plane's (two greens a site, 0.5), scales the one
//! injected model for this frame (the parked group's `noise_scales`,
//! `demoted_noise::frame_model`), so a plane of sixteen members is gated as
//! the quieter plane it is and one of three members as the noisier. A
//! frame-wide scale, not a per-site map: the fold takes one model a frame.
//!
//! # Values
//!
//! - `refused` (unset, empty; the default): only the groups the gate's
//!   assembly would not assemble (the gate refuses them, a member is
//!   missing, or the group is not four members); groups that pass are
//!   assembled as before. The owner's call on 2026-11-29 once its cost came
//!   down (`experiments/n11-perf-2026-11-29`).
//! - `gated`: nothing here runs (each refused group folded as its member 1,
//!   the default until 2026-11-29).
//! - `measured`: every group of two or more members, passing or not.
//! - `negate`: placebo, `measured` with every member's residual reversed.
//! - `measured-unscaled`: diagnostic, `measured` with every plane gated at
//!   the stack's model (no per-frame variance scale).
//! - `exact` (frontier plan P4 steps 3-5): every four-shot group whose
//!   members' positions are known is assembled from where its shots landed
//!   by the kernel of `strehl_core::exact_assembly`
//!   (`pixel_shift_cmd`'s `exact` module); a group it cannot take falls
//!   back to what `refused` does with it (passing groups assembled as
//!   before, refused ones rebuilt here).
//!
//! Only under `STREHL_PIXEL_SHIFT=remosaic` (or `remosaic-ungated`).
//! Record: `experiments/n11-measured-assembly-2026-11-29/README.md`.
// `!(x < limit)` is deliberate throughout: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};

use anyhow::{Context, Result};
use rayon::prelude::*;
use strehl_core::CfaPlane;
use strehl_core::clip::CONTAINER_MAX_DN;
use strehl_core::noise::NoiseModel;
use strehl_core::pixel_shift::cfa_colour;

/// The switch.
pub const ENV: &str = "STREHL_PIXEL_SHIFT_ASSEMBLY";

/// Which groups this assembly takes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    /// The gate decides, and this module does nothing (`gated`).
    Gated,
    /// Every group of two or more members.
    Measured,
    /// The default: only the groups the gate's assembly would not assemble.
    Refused,
    /// Placebo: `Measured` with the residuals reversed.
    Negate,
    /// Diagnostic: `Measured` with every plane gated at the stack's model
    /// (no per-frame variance scale), to separate the scale's effect on the
    /// fold's election from the assembly's.
    Unscaled,
    /// P4: the exact assembly where the positions allow it, `Refused`
    /// elsewhere.
    Exact,
    /// Diagnostic: `Exact` with every plane gated at the stack's model (no
    /// per-frame colour scales), to separate their effect on the fold from
    /// the assembly's.
    ExactUnscaled,
}

impl Mode {
    /// Unset, empty or `refused`: [`Mode::Refused`]; `gated`; `measured`;
    /// `negate`; `measured-unscaled`.
    pub fn parse(value: Option<&str>) -> Result<Self> {
        match value.map(str::trim) {
            None | Some("") | Some("refused") => Ok(Self::Refused),
            Some("gated") => Ok(Self::Gated),
            Some("measured") => Ok(Self::Measured),
            Some("negate") => Ok(Self::Negate),
            Some("measured-unscaled") => Ok(Self::Unscaled),
            Some("exact") => Ok(Self::Exact),
            Some("exact-unscaled") => Ok(Self::ExactUnscaled),
            Some(other) => {
                anyhow::bail!(
                    "{ENV}: expected gated, measured, refused, negate, measured-unscaled, exact or exact-unscaled, got {other:?}"
                )
            }
        }
    }

    pub fn from_env() -> Result<Self> {
        match std::env::var(ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Self::Refused),
            Err(e) => Err(e).context(ENV),
            Ok(v) => Self::parse(Some(&v)),
        }
    }

    /// Whether this module assembles anything.
    pub fn active(self) -> bool {
        self != Self::Gated
    }

    /// Whether a group the gate passes is assembled here too.
    pub fn takes_passing(self) -> bool {
        matches!(self, Self::Measured | Self::Negate | Self::Unscaled)
    }

    /// Whether a group the gate refuses is rebuilt from where its members
    /// were measured (the placebo does not count).
    pub fn rebuilds_refused(self) -> bool {
        matches!(
            self,
            Self::Refused | Self::Measured | Self::Unscaled | Self::Exact | Self::ExactUnscaled
        )
    }

    /// Whether four-shot groups are assembled exactly where they can be.
    pub fn exact(self) -> bool {
        matches!(self, Self::Exact | Self::ExactUnscaled)
    }

    /// The sign the members' residuals are applied with.
    pub fn sign(self) -> f64 {
        if self == Self::Negate { -1.0 } else { 1.0 }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Gated => "gated",
            Self::Measured => "measured",
            Self::Refused => "refused",
            Self::Negate => "negate",
            Self::Unscaled => "measured-unscaled",
            Self::Exact => "exact",
            Self::ExactUnscaled => "exact-unscaled",
        }
    }
}

/// The process's mode, read once (a malformed value fails the render where
/// `StackGroups::discover` reads it; frames then see [`Mode::Gated`]).
pub fn mode() -> Mode {
    static MODE: OnceLock<Mode> = OnceLock::new();
    *MODE.get_or_init(|| Mode::from_env().unwrap_or(Mode::Gated))
}

/// One member's registration against the group's reference member.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct MemberFit {
    pub offset: (isize, isize),
    pub residual: [f64; 2],
    /// Structure factor of the fit; at or under [`MEASURED`] the member
    /// was not measured and is not placed.
    pub structure: f64,
    /// Member flux over the reference's.
    pub gain: f64,
}

impl From<strehl_core::pixel_shift::Fit> for MemberFit {
    fn from(f: strehl_core::pixel_shift::Fit) -> Self {
        Self {
            offset: f.offset,
            residual: f.residual,
            structure: f.structure,
            gain: f.gain,
        }
    }
}

/// Members 2-4's fits from a four-shot group's check.
pub fn fits_of_check(c: &crate::pixel_shift_cmd::GroupCheck) -> Vec<MemberFit> {
    (1..4)
        .map(|k| MemberFit {
            offset: c.offsets[k],
            residual: c.residual[k],
            structure: c.precision[k],
            gain: c.gains[k],
        })
        .collect()
}

fn view(f: &strehl_raw::Frame) -> strehl_core::pixel_shift::MemberView<'_> {
    strehl_core::pixel_shift::MemberView {
        data: &f.data,
        stride: f.stride,
        buffer_height: f.buffer_height,
        active: [f.active.x, f.active.y, f.active.width, f.active.height],
        black: f.levels.black,
        white: f.levels.white,
    }
}

/// Register every member against `first`, as the four-shot check does
/// (central half, search of two photosites, every second position).
pub fn measure_members(first: &strehl_raw::Frame, others: &[strehl_raw::Frame]) -> Vec<MemberFit> {
    let reference = strehl_core::pixel_shift::Reference::new(&view(first), 2);
    others
        .iter()
        .map(|m| reference.register(&view(m), 2).into())
        .collect()
}

/// A fit's structure factor must exceed this for the member to be placed
/// (the four-shot gate's `measurable` test).
pub const MEASURED: f64 = 0.8;

/// A member is placed at most this far from the reference, photosites.
pub const MAX_SHIFT: f64 = 3.0;

/// How a member's placement varies over the frame: at reference site `p`
/// its shift is the whole-frame shift plus `a (p - centre)`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Field {
    pub centre: [f64; 2],
    pub a: [[f64; 2]; 2],
    /// The constant part the tiles add to the whole-frame shift (the
    /// whole-frame fit reads the central half).
    pub offset: [f64; 2],
    /// Survey A23 (`STREHL_HIGHLIGHT_ROW_TERM`): a displacement that is a
    /// function of the row alone, added to the affine part.
    pub rows: Option<RowTerm>,
}

impl Field {
    #[inline]
    fn at(&self, x: f64, y: f64) -> [f64; 2] {
        let (dx, dy) = (x - self.centre[0], y - self.centre[1]);
        let r = self.rows.map_or([0.0, 0.0], |r| r.at(y));
        [
            self.offset[0] + self.a[0][0] * dx + self.a[0][1] * dy + r[0],
            self.offset[1] + self.a[1][0] * dx + self.a[1][1] * dy + r[1],
        ]
    }

    /// A field that is a row term alone.
    pub fn of_rows(rows: RowTerm) -> Self {
        Self {
            centre: [0.0, 0.0],
            a: [[0.0; 2]; 2],
            offset: [0.0, 0.0],
            rows: Some(rows),
        }
    }
}

/// Knots of a [`RowTerm`], evenly over the active height (both ends
/// included).
pub const ROW_KNOTS: usize = 33;
/// Strips of rows the row term is measured on.
const ROW_STRIPS: usize = 24;
/// The row term's prior: the fast motion's amplitude, photosites rms
/// (MEASURED 0.08-0.10 px rms in both directions, survey 2 section 3.2), and
/// its correlation length in frame heights (a motion near one cycle per
/// readout decorrelates over about a sixth of the frame).
const ROW_AMPLITUDE: f64 = 0.10;
const ROW_LENGTH: f64 = 0.15;
/// No knot moves further than this from the whole-frame shift, photosites.
const ROW_BOUND: f64 = 0.3;
/// A strip's standard error is taken as at least this, photosites.
const ROW_SE_FLOOR: f64 = 0.02;

/// Survey A23: a short member's displacement against member 1 as a smooth
/// function of the row (the electronic shutter reads the rows one after
/// another, so a short exposure's rows each sample the rig's motion at
/// their own moment), relative to its whole-frame shift. Linear between
/// [`ROW_KNOTS`] knots; constant beyond the ends.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RowTerm {
    pub knots: [[f32; 2]; ROW_KNOTS],
    /// The active height the knots span, photosites.
    pub h: f32,
}

impl RowTerm {
    #[inline]
    pub fn at(&self, y: f64) -> [f64; 2] {
        let t = (y / f64::from(self.h.max(1.0))).clamp(0.0, 1.0) * (ROW_KNOTS - 1) as f64;
        let i = (t.floor() as usize).min(ROW_KNOTS - 2);
        let f = t - i as f64;
        let (a, b) = (self.knots[i], self.knots[i + 1]);
        [
            f64::from(a[0]) * (1.0 - f) + f64::from(b[0]) * f,
            f64::from(a[1]) * (1.0 - f) + f64::from(b[1]) * f,
        ]
    }

    /// The same term reversed (the placebo).
    pub fn negated(mut self) -> Self {
        for k in &mut self.knots {
            k[0] = -k[0];
            k[1] = -k[1];
        }
        self
    }

    /// The sum of two terms over the same height (a ladder's rungs chained).
    pub fn plus(mut self, other: &Self) -> Self {
        for (a, b) in self.knots.iter_mut().zip(&other.knots) {
            a[0] += b[0];
            a[1] += b[1];
        }
        self
    }
}

/// The posterior mean, at the knots, of a Gaussian process in the row with
/// the prior [`ROW_AMPLITUDE`] / [`ROW_LENGTH`] (`length` in photosites),
/// given measurements `(row, displacement, standard error)`; clamped to
/// [`ROW_BOUND`]. Far from every measurement it returns to zero (the
/// whole-frame shift): the term is bounded by the motion's measured size and
/// never extrapolates a local slope.
fn row_posterior(pts: &[(f64, [f64; 2], f64)], h: f64) -> RowTerm {
    let length = ROW_LENGTH * h;
    let kern = |a: f64, b: f64| ROW_AMPLITUDE.powi(2) * (-0.5 * ((a - b) / length).powi(2)).exp();
    let n = pts.len();
    // K + noise, solved for both axes at once (Gauss-Jordan; n is small).
    let mut m: Vec<Vec<f64>> = (0..n)
        .map(|i| {
            let mut row: Vec<f64> = (0..n).map(|j| kern(pts[i].0, pts[j].0)).collect();
            row[i] += pts[i].2.max(ROW_SE_FLOOR).powi(2);
            row.push(pts[i].1[0]);
            row.push(pts[i].1[1]);
            row
        })
        .collect();
    for c in 0..n {
        let p = (c..n)
            .max_by(|&a, &b| m[a][c].abs().total_cmp(&m[b][c].abs()))
            .unwrap_or(c);
        m.swap(c, p);
        let d = m[c][c];
        for v in &mut m[c] {
            *v /= d;
        }
        let pivot = m[c].clone();
        for (r, row) in m.iter_mut().enumerate() {
            let f = row[c];
            if r != c && f != 0.0 {
                for (v, p) in row[c..].iter_mut().zip(&pivot[c..]) {
                    *v -= f * p;
                }
            }
        }
    }
    let knots = std::array::from_fn(|q| {
        let y = h * q as f64 / (ROW_KNOTS - 1) as f64;
        let mut v = [0f64; 2];
        for (i, p) in pts.iter().enumerate() {
            let k = kern(y, p.0);
            v[0] += k * m[i][n];
            v[1] += k * m[i][n + 1];
        }
        v.map(|a| a.clamp(-ROW_BOUND, ROW_BOUND) as f32)
    });
    RowTerm { knots, h: h as f32 }
}

/// Survey A23 (`STREHL_HIGHLIGHT_ROW_TERM`): each member's row term against
/// `first`, from fits on [`ROW_STRIPS`] full-width strips of rows
/// (`Reference::new_in`, as the whole-frame fit), less its whole-frame fit.
/// A strip is used where its structure exceeds 0.9 (a short member's strip
/// with no glint reads nothing); `None` for an unplaced member and for one
/// with fewer than three strips measured.
pub fn measure_row_terms(
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame],
    fits: &[MemberFit],
) -> Vec<Option<RowTerm>> {
    let views: Vec<strehl_core::pixel_shift::MemberView<'_>> = members.iter().map(view).collect();
    let wholes: Vec<Option<[f64; 2]>> = fits
        .iter()
        .map(|fit| {
            placeable(fit).then(|| {
                [
                    fit.offset.0 as f64 + fit.residual[0],
                    fit.offset.1 as f64 + fit.residual[1],
                ]
            })
        })
        .collect();
    row_terms_of(&view(first), &views, &wholes)
}

/// [`measure_row_terms`] on views: each member's row term against `first`
/// about its whole-frame shift `wholes[k]` (`None`: not measured).
pub fn row_terms_of(
    first: &strehl_core::pixel_shift::MemberView<'_>,
    members: &[strehl_core::pixel_shift::MemberView<'_>],
    wholes: &[Option<[f64; 2]>],
) -> Vec<Option<RowTerm>> {
    let (w, h) = (first.active[2] as isize, first.active[3] as isize);
    let (inset_x, inset_y) = (128isize, 32isize);
    if w < 4 * inset_x || h < 2 * inset_y + 8 * ROW_STRIPS as isize {
        return vec![None; members.len()];
    }
    let sh = (h - 2 * inset_y) / ROW_STRIPS as isize;
    let strips: Vec<(f64, Vec<strehl_core::pixel_shift::Fit>)> = (0..ROW_STRIPS)
        .into_par_iter()
        .map(|i| {
            let roi = [inset_x, inset_y + i as isize * sh, w - 2 * inset_x, sh];
            let r = strehl_core::pixel_shift::Reference::new_in(first, 2, roi);
            let f = members.iter().map(|m| r.register(m, 2)).collect();
            ((roi[1] + roi[3] / 2) as f64, f)
        })
        .collect();
    wholes
        .iter()
        .enumerate()
        .map(|(k, whole)| {
            let whole = (*whole)?;
            let pts: Vec<(f64, [f64; 2], f64)> = strips
                .iter()
                .filter_map(|(y, f)| {
                    let f = f.get(k)?;
                    let d = [
                        f.offset.0 as f64 + f.residual[0] - whole[0],
                        f.offset.1 as f64 + f.residual[1] - whole[1],
                    ];
                    (f.structure > 0.9
                        && f.se.is_finite()
                        && d.iter().all(|v| v.is_finite() && v.abs() <= 1.0))
                    .then_some((*y, d, f.se))
                })
                .collect();
            (pts.len() >= 3).then(|| row_posterior(&pts, h as f64))
        })
        .collect()
}

/// Tiles of the field measurement, across and down.
const FIELD_TILES: [usize; 2] = [4, 3];
/// The affine field is used only when it lowers the tiles' rms
/// disagreement with the placement by at least this much, photosites.
const FIELD_GAIN: f64 = 0.02;
// No cap on a field's size: on the 2026-11-29 wing the one placed member
// a 1.5 px cap would have changed (2.67 px at a corner, frame 32) agreed
// with its group less without its field (robustness weight 0.78 against
// 0.81; MEASURED, `experiments/exposure-ladder-2026-12-04`).

/// Each member's placement field over the frame, from fits on a 4 x 3 grid
/// of tiles (`Reference::new_in`, as the whole-frame fit), less its
/// whole-frame fit: a robust least-squares affine field, kept only where it
/// explains the tiles better than the whole-frame shift by [`FIELD_GAIN`]
/// (`None` otherwise, and for an unplaced member).
pub fn measure_fields(
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame],
    fits: &[MemberFit],
) -> Vec<Option<Field>> {
    field_fits(first, members, fits)
        .into_iter()
        .map(|f| f.field)
        .collect()
}

/// One member's [`measure_fields`] result and how well the tiles agree with
/// it (P4's exact assembly gates a position on this).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct FieldFit {
    /// The field, where it is kept ([`measure_fields`]).
    pub field: Option<Field>,
    /// The tiles' rms disagreement with the placement the assembly uses (the
    /// field where kept, else the whole-frame shift), photosites, and the
    /// tiles it is over (structure over 0.9; a kept field's after its one
    /// outlier pass). `NaN` and 0 without tiles.
    pub rms: f64,
    pub tiles: usize,
}

/// [`measure_fields`] with each member's [`FieldFit`]: the same fields.
pub fn field_fits(
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame],
    fits: &[MemberFit],
) -> Vec<FieldFit> {
    let none = FieldFit {
        field: None,
        rms: f64::NAN,
        tiles: 0,
    };
    let (w, h) = (first.active.width as isize, first.active.height as isize);
    let inset = 128isize;
    if w < 4 * inset || h < 4 * inset {
        return vec![none; members.len()];
    }
    let (tw, th) = (
        (w - 2 * inset) / FIELD_TILES[0] as isize,
        (h - 2 * inset) / FIELD_TILES[1] as isize,
    );
    let v0 = view(first);
    // Per tile: its centre and each member's fit there.
    // The tiles in parallel, collected in row order (the same result).
    let tiles: Vec<([f64; 2], Vec<strehl_core::pixel_shift::Fit>)> = (0..FIELD_TILES[0]
        * FIELD_TILES[1])
        .into_par_iter()
        .map(|i| {
            let (tx, ty) = ((i % FIELD_TILES[0]) as isize, (i / FIELD_TILES[0]) as isize);
            let roi = [inset + tx * tw, inset + ty * th, tw, th];
            let r = strehl_core::pixel_shift::Reference::new_in(&v0, 2, roi);
            // Every fourth position each way: a tile is about 2,000 x 2,000.
            let f = members.iter().map(|m| r.register(&view(m), 4)).collect();
            (
                [(roi[0] + roi[2] / 2) as f64, (roi[1] + roi[3] / 2) as f64],
                f,
            )
        })
        .collect();
    let centre = [w as f64 / 2.0, h as f64 / 2.0];
    fits.iter()
        .enumerate()
        .map(|(k, fit)| {
            let whole = [
                fit.offset.0 as f64 + fit.residual[0],
                fit.offset.1 as f64 + fit.residual[1],
            ];
            let mut pts: Vec<([f64; 2], [f64; 2])> = tiles
                .iter()
                .filter_map(|(c, f)| {
                    let f = f[k];
                    (f.structure > 0.9 && f.residual.iter().all(|v| v.is_finite())).then(|| {
                        (
                            [c[0] - centre[0], c[1] - centre[1]],
                            [
                                f.offset.0 as f64 + f.residual[0] - whole[0],
                                f.offset.1 as f64 + f.residual[1] - whole[1],
                            ],
                        )
                    })
                })
                .collect();
            let rms = |pts: &[([f64; 2], [f64; 2])], f: &dyn Fn([f64; 2]) -> [f64; 2]| {
                (pts.iter()
                    .map(|(p, d)| {
                        let e = f(*p);
                        (d[0] - e[0]).powi(2) + (d[1] - e[1]).powi(2)
                    })
                    .sum::<f64>()
                    / pts.len().max(1) as f64)
                    .sqrt()
            };
            let all = pts.clone();
            let flat_all = FieldFit {
                field: None,
                rms: if all.is_empty() {
                    f64::NAN
                } else {
                    rms(&all, &|_| [0.0, 0.0])
                },
                tiles: all.len(),
            };
            let mut field = None;
            for _ in 0..2 {
                if pts.len() < 6 {
                    return flat_all;
                }
                let Some(mut f) = fit_affine(&pts) else {
                    return flat_all;
                };
                f.centre = centre;
                // Drop tiles far off the fit (a local fault), once.
                let res: Vec<f64> = pts
                    .iter()
                    .map(|(p, d)| {
                        let e = f.at(p[0] + centre[0], p[1] + centre[1]);
                        (d[0] - e[0]).hypot(d[1] - e[1])
                    })
                    .collect();
                let mut sorted = res.clone();
                sorted.sort_by(f64::total_cmp);
                let limit = (3.0 * sorted[sorted.len() / 2]).max(0.05);
                field = Some(f);
                if res.iter().all(|r| *r <= limit) {
                    break;
                }
                pts = pts
                    .into_iter()
                    .zip(&res)
                    .filter(|(_, r)| **r <= limit)
                    .map(|(p, _)| p)
                    .collect();
            }
            let Some(f) = field else {
                return flat_all;
            };
            let flat = rms(&pts, &|_| [0.0, 0.0]);
            let fitted = rms(&pts, &|p| f.at(p[0] + centre[0], p[1] + centre[1]));
            if flat - fitted >= FIELD_GAIN {
                FieldFit {
                    field: Some(f),
                    rms: fitted,
                    tiles: pts.len(),
                }
            } else {
                flat_all
            }
        })
        .collect()
}

/// Least-squares `d = offset + a p` over `(p, d)` (positions from the frame
/// centre).
fn fit_affine(pts: &[([f64; 2], [f64; 2])]) -> Option<Field> {
    let mut m = [[0f64; 6]; 6];
    let mut rhs = [[0f64; 3]; 2];
    for (p, d) in pts {
        let phi = [1.0, p[0], p[1]];
        for a in 0..3 {
            for b in 0..3 {
                m[a][b] += phi[a] * phi[b];
            }
            rhs[0][a] += phi[a] * d[0];
            rhs[1][a] += phi[a] * d[1];
        }
    }
    let inv = invert(&m, 3)?;
    let sol = |r: &[f64; 3]| -> [f64; 3] {
        std::array::from_fn(|a| (0..3).map(|b| inv[a][b] * r[b]).sum())
    };
    let (x, y) = (sol(&rhs[0]), sol(&rhs[1]));
    // The caller sets the centre the positions were taken from.
    Some(Field {
        centre: [0.0, 0.0],
        a: [[x[1], x[2]], [y[1], y[2]]],
        offset: [x[0], y[0]],
        rows: None,
    })
}

/// Where a member is read: its photosite `x + shift` sees what the
/// reference's `x` sees (plus `field` where measured); `gain` is its flux
/// over the reference's.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Placed {
    pub shift: [f64; 2],
    pub gain: f64,
    pub field: Option<Field>,
}

/// Each member's placement (`None`: not placed), the residuals applied with
/// `sign` (`-1` is the placebo, which reverses the field too).
pub fn placements(
    fits: &[MemberFit],
    fields: &[Option<Field>],
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame],
    sign: f64,
) -> Vec<Option<Placed>> {
    fits.iter()
        .zip(members)
        .enumerate()
        .map(|(k, (f, m))| {
            let same = m.stride == first.stride
                && m.buffer_height == first.buffer_height
                && m.active == first.active
                && m.levels == first.levels;
            place(f, fields.get(k).copied().flatten(), sign).filter(|_| same)
        })
        .collect()
}

/// Whether a member's whole-frame fit places it (what [`place`] tests;
/// the capture checker asks it before a retake).
pub fn placeable(f: &MemberFit) -> bool {
    place(f, None, 1.0).is_some()
}

/// One member's placement from its fit and field, but for the geometry
/// test [`placements`] adds.
fn place(f: &MemberFit, field: Option<Field>, sign: f64) -> Option<Placed> {
    let shift = [
        f.offset.0 as f64 + sign * f.residual[0],
        f.offset.1 as f64 + sign * f.residual[1],
    ];
    (f.structure > MEASURED
        && f.residual.iter().all(|v| v.is_finite())
        && f.gain.is_finite()
        && f.gain > 0.0
        && shift.iter().all(|s| s.abs() <= MAX_SHIFT))
    .then_some(Placed {
        shift,
        gain: f.gain,
        field: field.map(|mut fl| {
            fl.offset = fl.offset.map(|v| sign * v);
            fl.a = fl.a.map(|r| r.map(|v| sign * v));
            if sign < 0.0 {
                fl.rows = fl.rows.map(RowTerm::negated);
            }
            fl
        }),
    })
}

/// The regression's settings.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Params {
    /// Gaussian kernel of the near samples' mean, photosites (every colour).
    pub sigma_near: f64,
    /// Gaussian kernel of the green slope fit, photosites.
    pub sigma_green: f64,
    /// Gaussian kernel of the colour-difference slope fit, photosites.
    pub sigma_colour: f64,
    /// Degree of the green fit: 1 corrects the near samples' mean offset by
    /// the slope, 2 also by the curvature (the colour differences: 1).
    pub green_degree: usize,
    /// Ridge on the fit's terms, as a fraction of the kernel's weight sum.
    pub ridge: f64,
    /// Whether the robustness weight is computed (off: every member at 1).
    pub robust: bool,
    /// Whether a block of tiles each with their own stencils runs as one
    /// region ([`Lanes`]; off: one tile at a time). The same values either
    /// way, bit for bit; only the speed differs.
    pub lanes: bool,
}

/// The settings a render uses. Chosen on the synthetic groups of the tests
/// (`the_kernel_widths_were_chosen_on_known_truth`), not fitted to a stack.
pub const PARAMS: Params = Params {
    sigma_near: 0.3,
    sigma_green: 0.7,
    sigma_colour: 0.8,
    green_degree: 2,
    ridge: 0.02,
    robust: true,
    lanes: true,
};

/// Samples within this distance of a site, photosites, are its near
/// samples when there are any.
const NEAR_CUT: f64 = 0.75;

/// Side of a block of the check's stencils (a member's field is followed
/// block by block), photosites.
const CHECK_BLOCK: usize = 256;
/// Side of a robustness tile, photosites.
pub const ROBUST_TILE: usize = 32;
/// Side of a stencil tile and height of a band, photosites. Must exceed
/// twice the read reach below a band (`assemble`'s write-back order).
const TILE: usize = 16;
/// A member's chi over the tile's median at which its weight starts to
/// fall, and at which it reaches zero.
pub const RHO_LO: f32 = 2.0;
pub const RHO_HI: f32 = 4.0;
/// The check samples every this many member rows (a robustness tile then
/// holds 64 of each member's greens).
const CHECK_EVERY: isize = 8;
/// Fewest samples a tile's chi needs.
const CHECK_MIN: u32 = 32;
/// A coefficient at least this large decides whether a clipped sample
/// makes the site clipped; smaller ones are dropped.
const SIGNIFICANT: f32 = 0.02;

/// The virtual group's offsets: its default assembly reads back the
/// rebuilt colours.
pub const OUTPUT_OFFSETS: [(isize, isize); 4] = [(0, 0), (1, 0), (1, 1), (0, 1)];

/// The variance of an assembled four-shot plane's green over one sample's
/// (two greens a site): the unit of [`Outcome::variance_scale`].
pub const ASSEMBLED_GREEN: f64 = 0.5;

/// The members' common geometry and levels.
#[derive(Clone, Copy, Debug)]
pub struct Layout {
    pub w: usize,
    pub h: usize,
    pub ax: usize,
    pub ay: usize,
    pub stride: usize,
    pub buffer_height: usize,
    pub black: f32,
    pub white: f32,
    /// White balance `[r, g, b]` (`align_cmd::wb_gains`).
    pub wb: [f32; 3],
}

impl Layout {
    pub fn of(f: &strehl_raw::Frame) -> Self {
        Self {
            w: f.active.width,
            h: f.active.height,
            ax: f.active.x,
            ay: f.active.y,
            stride: f.stride,
            buffer_height: f.buffer_height,
            black: f.levels.black,
            white: f.levels.white,
            wb: crate::align_cmd::wb_gains(&f.wb_coeffs),
        }
    }

    /// Black-subtracted level from which a sample is pinned at the raw
    /// container's maximum (highlight fusion's test, `CONTAINER_MAX_DN - 2`):
    /// it no longer follows the scene. Samples between the model's white level
    /// and this are real data and are used.
    fn clip(&self) -> f32 {
        f32::from(CONTAINER_MAX_DN - 2) - self.black
    }

    #[inline]
    fn index(&self, x: isize, y: isize) -> usize {
        (self.ay as isize + y) as usize * self.stride + (self.ax as isize + x) as usize
    }
}

/// What one assembly did.
#[derive(Clone, Debug, Default)]
pub struct Outcome {
    /// Members of the group, the reference included, and those placed.
    pub members: usize,
    pub placed: usize,
    /// Each member's placement (the reference's is zero).
    pub shifts: Vec<Option<[f64; 2]>>,
    /// Each member's largest displacement by its measured field over the
    /// frame (0 where only the whole-frame shift is used), photosites.
    pub field_px: Vec<f64>,
    /// Per member: mean robustness weight over the tiles, and the share of
    /// tiles under one half.
    pub mean_weight: Vec<f32>,
    pub refused_tiles: Vec<f32>,
    /// Mean over sites of each colour's `sum c^2` (its variance in single
    /// samples).
    pub green_factor: f64,
    pub red_factor: f64,
    pub blue_factor: f64,
    /// Sites with a colour written clipped, and all sites.
    pub clipped: u64,
    pub sites: u64,
}

impl Outcome {
    /// The frame's variance over an assembled four-shot plane's.
    pub fn variance_scale(&self) -> f32 {
        (self.green_factor / ASSEMBLED_GREEN) as f32
    }

    /// The line a render prints for one assembled group.
    pub fn report(&self, index: usize, why: &str) -> String {
        let members: Vec<String> = self
            .shifts
            .iter()
            .enumerate()
            .skip(1)
            .map(|(k, s)| match s {
                Some(s) => format!(
                    "m{} ({:+.2}, {:+.2}) field {:.2} w {:.2}",
                    k + 1,
                    s[0],
                    s[1],
                    self.field_px.get(k).copied().unwrap_or(0.0),
                    self.mean_weight.get(k).copied().unwrap_or(f32::NAN)
                ),
                None => format!("m{} not placed", k + 1),
            })
            .collect();
        format!(
            "pixel shift     : frame {index} assembled from measured positions ({ENV}, {why}): {}; green variance {:.3} of a sample ({:.2} x an assembled plane), red {:.3}, blue {:.3}; {:.4} % of sites clipped",
            members.join(", "),
            self.green_factor,
            self.variance_scale(),
            self.red_factor,
            self.blue_factor,
            100.0 * self.clipped as f64 / self.sites.max(1) as f64
        )
    }
}

/// One stencil tap: member, buffer offset from the site, coefficient
/// (exposure gain folded in), and whether a clipped sample there matters.
#[derive(Clone, Copy, Debug)]
struct Tap {
    k: usize,
    dx: isize,
    dy: isize,
    c: f32,
    sig: bool,
}

/// One colour's stencil for one parity of a tile.
#[derive(Clone, Debug, Default)]
struct Stencil {
    taps: Vec<Tap>,
    /// `sum c^2` before the exposure gains: the estimate's variance in
    /// single samples.
    sq: f32,
}

/// A placed member as the stencils read it.
#[derive(Clone, Copy, Debug)]
struct Src {
    shift: [f64; 2],
    inv: f32,
    field: Option<Field>,
}

impl Src {
    /// This member placed by its shift at reference site `(x, y)`.
    #[inline]
    fn at(&self, x: f64, y: f64) -> Src {
        match self.field {
            None => *self,
            Some(f) => {
                let d = f.at(x, y);
                Src {
                    shift: [self.shift[0] + d[0], self.shift[1] + d[1]],
                    inv: self.inv,
                    field: None,
                }
            }
        }
    }
}

/// Every member placed by its shift at `(x, y)`.
fn local(srcs: &[Option<Src>], x: f64, y: f64) -> Vec<Option<Src>> {
    srcs.iter().map(|s| s.map(|s| s.at(x, y))).collect()
}

#[inline]
fn gauss(r2: f64, sigma: f64) -> f64 {
    (-r2 / (2.0 * sigma * sigma)).exp()
}

/// The estimate of colour `colour` at site `(x, y)` as a linear stencil on
/// every placed member's samples of that colour within two photosites:
/// the near samples' kernel mean ([`Params::sigma_near`]), moved to the
/// site by the local slope times their mean offset, the slope from a
/// local-linear fit over the wider kernel `sigma_slope` (ridge on the slope
/// terms). For a clean group the near samples sit on the site and the
/// stencil is their mean; for a swayed one it is the default's first-order
/// compensation, with the slope from every member's samples; where no
/// sample sits near, the nearest ones are interpolated. Each sample also
/// carries its member's robustness weight `weights[k]`.
#[allow(clippy::too_many_arguments)]
fn stencil(
    srcs: &[Option<Src>],
    weights: &[f32],
    colour: usize,
    x: isize,
    y: isize,
    sigma_near: f64,
    sigma_slope: f64,
    degree: usize,
    ridge: f64,
) -> Stencil {
    // Candidates: (k, dx, dy, rel x, rel y, near weight, slope weight).
    type Cand = (usize, isize, isize, f64, f64, f64, f64);
    let mut cand: Vec<Cand> = Vec::with_capacity(64);
    for (k, s) in srcs.iter().enumerate() {
        let (Some(s), wk) = (s, f64::from(weights[k])) else {
            continue;
        };
        if !(wk > 0.0) {
            continue;
        }
        let p = [x as f64 + s.shift[0], y as f64 + s.shift[1]];
        let i = [p[0].floor(), p[1].floor()];
        let f = [p[0] - i[0], p[1] - i[1]];
        for ny in -2isize..=2 {
            for nx in -2isize..=2 {
                let (qx, qy) = (i[0] as isize + nx, i[1] as isize + ny);
                if cfa_colour(qx, qy) != colour {
                    continue;
                }
                let rel = [nx as f64 - f[0], ny as f64 - f[1]];
                let r2 = rel[0] * rel[0] + rel[1] * rel[1];
                cand.push((
                    k,
                    qx - x,
                    qy - y,
                    rel[0],
                    rel[1],
                    gauss(r2, sigma_near) * wk,
                    gauss(r2, sigma_slope) * wk,
                ));
            }
        }
    }
    let nmax = cand.iter().map(|c| c.5).fold(0.0, f64::max);
    let smax = cand.iter().map(|c| c.6).fold(0.0, f64::max);
    if !(nmax > 0.0) {
        return Stencil::default();
    }
    for c in &mut cand {
        if c.5 < 1e-6 * nmax {
            c.5 = 0.0;
        }
        if c.6 < 1e-4 * smax {
            c.6 = 0.0;
        }
    }
    cand.retain(|c| c.5 > 0.0 || c.6 > 0.0);
    // Near samples: those within NEAR_CUT when any is, so a clean group's
    // samples on the site are not diluted by the ring a photosite away;
    // where none is, the kernel over all (an interpolation).
    let r2 = |c: &Cand| c.3 * c.3 + c.4 * c.4;
    if cand
        .iter()
        .any(|c| c.5 > 0.0 && r2(c) <= NEAR_CUT * NEAR_CUT)
    {
        for c in &mut cand {
            if r2(c) > NEAR_CUT * NEAR_CUT {
                c.5 = 0.0;
            }
        }
    }
    let wn: f64 = cand.iter().map(|c| c.5).sum();
    // The basis: `1, dx, dy`, and for degree 2 `dx^2, dx dy, dy^2`.
    let n = if degree >= 2 { 6 } else { 3 };
    let basis = |rx: f64, ry: f64| -> [f64; 6] { [1.0, rx, ry, rx * rx, rx * ry, ry * ry] };
    // The near samples' mean of each basis function: the polynomial's
    // terms evaluated where the near mean sits.
    let mut mbar = [0f64; 6];
    for c in &cand {
        let phi = basis(c.3, c.4);
        for (t, m) in mbar.iter_mut().enumerate().take(n) {
            *m += c.5 * phi[t] / wn;
        }
    }
    // Normal equations over the slope kernel, ridge on every term but the
    // constant; the inverse's rows 1.. give each sample's share of the
    // polynomial's terms. A degenerate fit corrects nothing.
    let mut m = [[0f64; 6]; 6];
    for c in &cand {
        let phi = basis(c.3, c.4);
        for a in 0..n {
            for b in 0..n {
                m[a][b] += c.6 * phi[a] * phi[b];
            }
        }
    }
    let total = m[0][0];
    for (t, row) in m.iter_mut().enumerate().take(n).skip(1) {
        row[t] += ridge * total;
    }
    let inv = if total > 0.0 { invert(&m, n) } else { None };
    let mut st = Stencil::default();
    for &(k, dx, dy, rx, ry, gn, gs) in &cand {
        let mut c = gn / wn;
        if let Some(inv) = &inv {
            let phi = basis(rx, ry);
            for t in 1..n {
                let share: f64 = (0..n).map(|b| inv[t][b] * phi[b]).sum::<f64>() * gs;
                c -= mbar[t] * share;
            }
        }
        st.taps.push(Tap {
            k,
            dx,
            dy,
            c: c as f32,
            sig: c.abs() as f32 >= SIGNIFICANT,
        });
    }
    // Drop the coefficients under DROP of the largest (the slope and
    // curvature terms spread small ones over every sample in reach) and
    // give their sum back to the rest in proportion, so the stencil still
    // sums to one.
    let cmax = st.taps.iter().map(|t| t.c.abs()).fold(0.0, f32::max);
    let before: f32 = st.taps.iter().map(|t| t.c).sum();
    st.taps.retain(|t| t.c.abs() >= DROP * cmax);
    let after: f32 = st.taps.iter().map(|t| t.c).sum();
    if after.abs() > 1e-6 {
        let k = before / after;
        for t in &mut st.taps {
            t.c *= k;
        }
    }
    st.sq = st.taps.iter().map(|t| t.c * t.c).sum();
    st
}

/// A stencil coefficient under this fraction of its largest is dropped.
const DROP: f32 = 0.002;

/// The inverse of the leading `n x n` block of `m` (Gauss-Jordan, partial
/// pivoting), `None` when it is singular.
fn invert(m: &[[f64; 6]; 6], n: usize) -> Option<[[f64; 6]; 6]> {
    let mut a = *m;
    let mut inv = [[0f64; 6]; 6];
    for (i, row) in inv.iter_mut().enumerate().take(n) {
        row[i] = 1.0;
    }
    let scale = (0..n).map(|i| a[i][i].abs()).fold(0.0, f64::max);
    for col in 0..n {
        let p = (col..n).max_by(|&i, &j| a[i][col].abs().total_cmp(&a[j][col].abs()))?;
        if !(a[p][col].abs() > 1e-12 * scale) {
            return None;
        }
        a.swap(col, p);
        inv.swap(col, p);
        let d = a[col][col];
        for j in 0..n {
            a[col][j] /= d;
            inv[col][j] /= d;
        }
        for i in 0..n {
            if i != col {
                let f = a[i][col];
                if f != 0.0 {
                    for j in 0..n {
                        a[i][j] -= f * a[col][j];
                        inv[i][j] -= f * inv[col][j];
                    }
                }
            }
        }
    }
    Some(inv)
}

/// A coordinate outside `0..n` folded back by whole CFA periods (two
/// photosites), so the sample keeps its colour; only within a few
/// photosites of the frame's edge.
#[inline]
fn reflect(q: isize, n: usize) -> isize {
    let n = n as isize;
    if q < 0 {
        q + 2 * ((-q + 1) / 2)
    } else if q >= n {
        q - 2 * ((q - n) / 2 + 1)
    } else {
        q
    }
}

/// The robustness check: per member and robustness tile, the mean over its
/// sampled greens of `(v - estimate)^2 / variance`, the estimate being the
/// other placed members' green at the same scene point by the same
/// stencils as the assembly (so a correctly placed member reads its noise,
/// about 1, even on detail), each other member weighted by `prior` (the
/// first pass's weights, or 1). `NaN` where a tile has too few samples.
fn check(
    snap: &Snap,
    srcs: &[Option<Src>],
    l: &Layout,
    noise: &NoiseModel,
    params: &Params,
    prior: Option<&[Vec<f32>]>,
    tile_rows: Option<&[bool]>,
) -> Vec<Vec<f32>> {
    let (tx, ty) = (l.w.div_ceil(ROBUST_TILE), l.h.div_ceil(ROBUST_TILE));
    let placed: Vec<usize> = (0..srcs.len()).filter(|&k| srcs[k].is_some()).collect();
    let mut chi = vec![vec![f32::NAN; tx * ty]; srcs.len()];
    if placed.len() < 2 {
        return chi;
    }
    let clip = l.clip();
    // Member k's view of the others near reference site `(x, y)`: member
    // j's photosite `q + s_j - s_k` sees what member k's `q` sees.
    let relative = |k: usize, x: f64, y: f64| -> Vec<Option<Src>> {
        let here = local(srcs, x, y);
        let sk = here[k].expect("placed");
        here.iter()
            .enumerate()
            .map(|(j, s)| {
                let s = (*s)?;
                (j != k).then_some(Src {
                    shift: [s.shift[0] - sk.shift[0], s.shift[1] - sk.shift[1]],
                    inv: s.inv,
                    field: None,
                })
            })
            .collect()
    };
    let (bx, by) = (l.w.div_ceil(CHECK_BLOCK), l.h.div_ceil(CHECK_BLOCK));
    let centre = |b: usize, n: usize| ((b * CHECK_BLOCK + CHECK_BLOCK / 2).min(n)) as f64;
    // The two green parities' stencils at member k's photosite, under
    // `weights`, gains folded in.
    let stencils = |rel: &[Option<Src>], weights: &[f32]| -> [Stencil; 2] {
        [(1isize, 0isize), (0, 1)].map(|(px, py)| {
            let mut st = stencil(
                rel,
                weights,
                1,
                px,
                py,
                params.sigma_near,
                params.sigma_green,
                params.green_degree,
                params.ridge,
            );
            for t in &mut st.taps {
                t.c *= rel[t.k].expect("placed").inv;
            }
            st
        })
    };
    let ones = vec![1f32; srcs.len()];
    // Per member and block: the others relative to it there, and the
    // stencils of the two green parities under weight 1.
    type Block = (Vec<Option<Src>>, [Stencil; 2]);
    let blocks: Vec<Option<Vec<Block>>> = (0..srcs.len())
        .map(|k| {
            srcs[k]?;
            Some(
                (0..bx * by)
                    .map(|b| {
                        let rel = relative(k, centre(b % bx, l.w), centre(b / bx, l.h));
                        let st = stencils(&rel, &ones);
                        (rel, st)
                    })
                    .collect(),
            )
        })
        .collect();
    let reach: Vec<isize> = blocks
        .iter()
        .map(|g| {
            g.as_ref().map_or(0, |g| {
                g.iter()
                    .flat_map(|(_, s)| s.iter().flat_map(|s| s.taps.iter()))
                    .map(|t| t.dx.abs().max(t.dy.abs()))
                    .max()
                    .unwrap_or(0)
            }) + 1
        })
        .collect();
    let rows: Vec<Vec<(f64, u32)>> = (0..ty)
        .into_par_iter()
        .map(|tyi| {
            let mut sums = vec![(0f64, 0u32); srcs.len() * tx];
            // A partial assembly's rows of tiles not wanted: no samples (NaN).
            if tile_rows.is_some_and(|r| !r[tyi]) {
                return sums;
            }
            let (y_lo, y_hi) = (
                (tyi * ROBUST_TILE) as f64,
                ((tyi + 1) * ROBUST_TILE).min(l.h) as f64,
            );
            let byi = (tyi * ROBUST_TILE / CHECK_BLOCK).min(by - 1);
            for &k in &placed {
                let (Some(sk), Some(blk)) = (srcs[k], blocks[k].as_ref()) else {
                    continue;
                };
                let sk = sk.at(l.w as f64 / 2.0, (y_lo + y_hi) / 2.0);
                let reach = reach[k];
                let (w, h) = (l.w as isize, l.h as isize);
                // Per tile of this row: the stencils under the prior, where
                // it is not 1 for every other member.
                let mut under: Vec<Option<[Stencil; 2]>> = vec![None; tx];
                if let Some(prior) = prior {
                    for (txi, slot) in under.iter_mut().enumerate() {
                        let wts: Vec<f32> = (0..srcs.len())
                            .map(|j| {
                                if j == 0 {
                                    1.0
                                } else {
                                    prior[j][tyi * tx + txi]
                                }
                            })
                            .collect();
                        if wts.iter().enumerate().any(|(j, v)| j != k && *v < 1.0) {
                            let rel = relative(
                                k,
                                ((txi * ROBUST_TILE + ROBUST_TILE / 2).min(l.w)) as f64,
                                (y_lo + y_hi) / 2.0,
                            );
                            *slot = Some(stencils(&rel, &wts));
                        }
                    }
                }
                let q0 = (y_lo + sk.shift[1]).ceil() as isize;
                let q1 = (y_hi + sk.shift[1]).ceil() as isize;
                for qy in q0..q1 {
                    if qy.rem_euclid(CHECK_EVERY) != 0 || qy < reach || qy >= h - reach {
                        continue;
                    }
                    let py = qy as f64 - sk.shift[1];
                    if py < 0.0 || py >= l.h as f64 {
                        continue;
                    }
                    // The row's greens in runs of one robustness tile (and so
                    // one stencil): tap by tap over a run from the copy, then
                    // each site's term added in column order, as before.
                    let mut sites: Vec<(isize, usize)> = Vec::new();
                    let mut qx = (qy + 1).rem_euclid(2);
                    while qx < w {
                        let x = qx;
                        qx += 2;
                        if x < reach || x >= w - reach {
                            continue;
                        }
                        let px = x as f64 - sk.shift[0];
                        if px < 0.0 || px >= l.w as f64 {
                            continue;
                        }
                        sites.push((x, (px as usize / ROBUST_TILE).min(tx - 1)));
                    }
                    let plane =
                        CfaPlane::rggb_at(((qy + 1).rem_euclid(2)) as usize, qy as usize % 2);
                    let row = qy as usize * snap.w2;
                    let mut a = 0;
                    while a < sites.len() {
                        let (x_a, tile) = sites[a];
                        let mut b = a + 1;
                        while b < sites.len()
                            && sites[b].1 == tile
                            && sites[b].0 == sites[b - 1].0 + 2
                        {
                            b += 1;
                        }
                        let n = b - a;
                        let px = x_a as f64 - sk.shift[0];
                        let st = match &under[tile] {
                            Some(s) => s,
                            None => &blk[byi * bx + (px as usize / CHECK_BLOCK).min(bx - 1)].1,
                        };
                        // Green photosites: (odd, even) or (even, odd).
                        let s = &st[if x_a.rem_euclid(2) == 1 { 0 } else { 1 }];
                        // A stencil under the prior can lean on samples further
                        // out than any under weight 1 (a near member refused
                        // leaves the far ones), past the reach the sites keep
                        // from the edge: a run whose taps would fall outside
                        // the copy is not checked. Every run the reach alone
                        // kept inside is checked exactly as before, so a render
                        // that never met such a run is unchanged (survey A23's
                        // rebuilt passing highlight groups met one).
                        let inside = s.taps.iter().all(|t| {
                            let (ty, tx) = (qy + t.dy, x_a + t.dx);
                            ty >= 0
                                && tx >= 0
                                && ty as usize * snap.w2 + (tx as usize >> 1) + n
                                    <= snap.g[t.k].len()
                        });
                        if !s.taps.is_empty() && inside {
                            let mut est = [0f32; ROBUST_TILE / 2 + 1];
                            let mut clipped = [false; ROBUST_TILE / 2 + 1];
                            let (est, clipped) = (&mut est[..n], &mut clipped[..n]);
                            check_run(&s.taps, snap, (qy, x_a), [l.black, clip], est, clipped);
                            let own = &snap.g[k][row + (x_a as usize >> 1)..][..n];
                            for j in 0..n {
                                let v = f32::from(own[j]) - l.black;
                                if !(v < clip) || clipped[j] {
                                    continue;
                                }
                                let vv = v * sk.inv;
                                let var = noise.variance(plane, vv.max(0.0)) * (1.0 + s.sq);
                                let e = vv - est[j];
                                let cell = &mut sums[k * tx + tile];
                                cell.0 += f64::from(e * e / var.max(1e-6));
                                cell.1 += 1;
                            }
                        }
                        a = b;
                    }
                }
            }
            sums
        })
        .collect();
    for (tyi, sums) in rows.iter().enumerate() {
        for k in 0..srcs.len() {
            for txi in 0..tx {
                let (s, n) = sums[k * tx + txi];
                if n >= CHECK_MIN {
                    chi[k][tyi * tx + txi] = (s / f64::from(n)) as f32;
                }
            }
        }
    }
    chi
}

/// One run of the check's greens of one parity from row `qy`, column `x_a`
/// on: each site's estimate from the other members, tap by tap in the
/// stencil's order, and whether a tap read a pinned sample (`k`:
/// `[black, clip]`).
#[inline]
fn check_run(
    taps: &[Tap],
    snap: &Snap,
    at: (isize, isize),
    k: [f32; 2],
    est: &mut [f32],
    clipped: &mut [bool],
) {
    #[cfg(target_arch = "x86_64")]
    if wide() {
        // SAFETY: the CPU reports the features the copy is compiled for.
        return unsafe { check_run_wide(taps, snap, at, k, est, clipped) };
    }
    check_run_impl(taps, snap, at, k, est, clipped)
}

#[cfg(target_arch = "x86_64")]
#[target_feature(enable = "avx512f,avx512vl,avx2")]
unsafe fn check_run_wide(
    taps: &[Tap],
    snap: &Snap,
    at: (isize, isize),
    k: [f32; 2],
    est: &mut [f32],
    clipped: &mut [bool],
) {
    check_run_impl(taps, snap, at, k, est, clipped)
}

#[inline(always)]
fn check_run_impl(
    taps: &[Tap],
    snap: &Snap,
    (qy, x_a): (isize, isize),
    [black, clip]: [f32; 2],
    est: &mut [f32],
    clipped: &mut [bool],
) {
    let n = est.len();
    for t in taps {
        let i = (qy + t.dy) as usize * snap.w2 + ((x_a + t.dx) as usize >> 1);
        let src = &snap.g[t.k][i..i + n];
        let c = t.c;
        for ((e, z), &u) in est.iter_mut().zip(clipped.iter_mut()).zip(src) {
            let u = f32::from(u) - black;
            let ok = u < clip;
            *e += if ok { c * u } else { 0.0 };
            *z |= !ok;
        }
    }
}

/// Robustness weights from the check: per tile, each member's chi over the
/// median member's (clamped to 1-2, the noise-only level to twice it),
/// mapped from 1 at [`RHO_LO`] to 0 at [`RHO_HI`]; the reference at 1;
/// then, with `dilate`, the minimum over the 3 x 3 neighbouring tiles.
fn weights_from(
    chi: &[Vec<f32>],
    srcs: &[Option<Src>],
    tx: usize,
    ty: usize,
    dilate: bool,
) -> Vec<Vec<f32>> {
    let n = tx * ty;
    let mut raw = vec![vec![1f32; n]; chi.len()];
    for t in 0..n {
        let mut v: Vec<f32> = (0..chi.len())
            .filter(|&k| srcs[k].is_some())
            .map(|k| chi[k][t])
            .filter(|c| c.is_finite())
            .collect();
        if v.len() < 2 {
            continue;
        }
        v.sort_by(f32::total_cmp);
        let mid = v.len() / 2;
        let median = if v.len().is_multiple_of(2) {
            0.5 * (v[mid - 1] + v[mid])
        } else {
            v[mid]
        };
        // At most twice the noise: a tile where most members are misplaced
        // still refuses them (the reference keeps weight 1).
        let reference = median.clamp(1.0, 2.0);
        for k in 1..chi.len() {
            let c = chi[k][t];
            if srcs[k].is_some() && c.is_finite() {
                raw[k][t] = ((RHO_HI - c / reference) / (RHO_HI - RHO_LO)).clamp(0.0, 1.0);
            }
        }
    }
    if !dilate {
        return raw;
    }
    let mut out = raw.clone();
    for k in 1..chi.len() {
        for yi in 0..ty {
            for xi in 0..tx {
                let mut m = 1f32;
                for dy in -1isize..=1 {
                    for dx in -1isize..=1 {
                        let (a, b) = (xi as isize + dx, yi as isize + dy);
                        if a >= 0 && b >= 0 && (a as usize) < tx && (b as usize) < ty {
                            m = m.min(raw[k][b as usize * tx + a as usize]);
                        }
                    }
                }
                out[k][yi * tx + xi] = m;
            }
        }
    }
    out
}

/// Member weights at a stencil tile's centre, bilinear over the
/// robustness tiles.
fn weights_at(grid: &[Vec<f32>], tx: usize, ty: usize, cx: f64, cy: f64) -> Vec<f32> {
    let u = (cx / ROBUST_TILE as f64 - 0.5).clamp(0.0, (tx - 1) as f64);
    let v = (cy / ROBUST_TILE as f64 - 0.5).clamp(0.0, (ty - 1) as f64);
    let (x0, y0) = (u.floor() as usize, v.floor() as usize);
    let (x1, y1) = ((x0 + 1).min(tx - 1), (y0 + 1).min(ty - 1));
    let (fx, fy) = ((u - x0 as f64) as f32, (v - y0 as f64) as f32);
    grid.iter()
        .map(|g| {
            let a = g[y0 * tx + x0] * (1.0 - fx) + g[y0 * tx + x1] * fx;
            let b = g[y1 * tx + x0] * (1.0 - fx) + g[y1 * tx + x1] * fx;
            a * (1.0 - fy) + b * fy
        })
        .collect()
}

/// Side of the blocks over which a member's field is taken as constant
/// (it moves a member by about 0.006 px across one on the A7CR rig), and
/// over which tiles with every weight 1 share their stencils, photosites.
const BLOCK: usize = 128;

/// The centre of the block holding site `(x, y)`, within a `w x h` frame.
#[inline]
fn block_centre(x: usize, y: usize, w: usize, h: usize) -> (f64, f64) {
    (
        ((x / BLOCK) * BLOCK + BLOCK / 2).min(w) as f64,
        ((y / BLOCK) * BLOCK + BLOCK / 2).min(h) as f64,
    )
}

/// The four parities' stencils of one colour for the tile at `(x0, y0)`,
/// each member placed where the tile's block centre `centre` is. Green's
/// coefficients carry the members' exposure gains (they apply to raw
/// samples); the colour differences' do not (theirs are gain-corrected).
#[allow(clippy::too_many_arguments)]
fn tile_stencils(
    srcs: &[Option<Src>],
    weights: &[f32],
    colour: usize,
    x0: usize,
    y0: usize,
    centre: (f64, f64),
    params: &Params,
) -> [Stencil; 4] {
    let (slope, degree) = if colour == 1 {
        (params.sigma_green, params.green_degree)
    } else {
        (params.sigma_colour, 1)
    };
    let srcs = &local(srcs, centre.0, centre.1);
    std::array::from_fn(|p| {
        let (px, py) = (p % 2, p / 2);
        let mut st = stencil(
            srcs,
            weights,
            colour,
            (x0 + px) as isize,
            (y0 + py) as isize,
            params.sigma_near,
            slope,
            degree,
            params.ridge,
        );
        if colour == 1 {
            // Fold each member's exposure gain into its coefficients.
            for t in &mut st.taps {
                t.c *= srcs[t.k].expect("placed").inv;
            }
        }
        st
    })
}

/// One block's stencils, red, green and blue, under weight 1 for every
/// member.
type BlockSet = [[Stencil; 4]; 3];

/// A tile's stencils of one colour: its block's (from `cache`, by block
/// row) when every member's weight is 1, else built for its weights, or
/// taken from `memo` where a tile before it had the same solve.
#[allow(clippy::too_many_arguments)]
fn stencils_for<'a>(
    cache: &'a HashMap<usize, Vec<BlockSet>>,
    memo: &StencilMemo,
    srcs: &[Option<Src>],
    wts: &[f32],
    colour: usize,
    (x0, y0): (usize, usize),
    (w, h): (usize, usize),
    params: &Params,
) -> St<'a> {
    if wts.iter().all(|v| *v == 1.0) {
        return St::Block(&cache[&(y0 / BLOCK)][x0 / BLOCK][colour]);
    }
    let c = block_centre(x0, y0, w, h);
    let key = memo_key(&local(srcs, c.0, c.1), wts, colour, x0, y0);
    if let Some(st) = memo.0.borrow().get(&key) {
        return St::Own(std::rc::Rc::clone(st));
    }
    let st = std::rc::Rc::new(tile_stencils(srcs, wts, colour, x0, y0, c, params));
    memo.0.borrow_mut().insert(key, std::rc::Rc::clone(&st));
    St::Own(st)
}

/// A tile's stencils of one colour: its block's, from the cache, or its
/// own, shared with the tiles of its strip that had the same solve.
enum St<'a> {
    Block(&'a [Stencil; 4]),
    Own(std::rc::Rc<[Stencil; 4]>),
}

impl std::ops::Deref for St<'_> {
    type Target = [Stencil; 4];
    fn deref(&self) -> &[Stencil; 4] {
        match self {
            St::Block(s) => s,
            St::Own(s) => s,
        }
    }
}

/// One colour's stencils for a block of tiles each with their own, run as
/// one region: per parity, the union of the tiles' taps (member and
/// offset), and for each tap every site's coefficient and significance:
/// those of its tile's own tap, or 0 and not significant where its tile
/// has none. [`stencil`] makes a stencil's taps by member, then row, then
/// column offset, so each tile's taps keep their order within the union;
/// a tap a tile lacks adds `0 * v` (a signed zero) to its sites' sums,
/// which leaves each sum as it was, and never marks one pinned. Every
/// site's estimate is its own tile's stencil's, bit for bit.
struct Lanes {
    parity: [LaneParity; 4],
}

/// [`Lanes`] for one parity: `n` sites a row, the taps (member, column and
/// row offset), and per tap `n` coefficients and significances (tap-major);
/// `empty` marks the sites of a tile whose stencil has no tap (no estimate).
struct LaneParity {
    n: usize,
    taps: Vec<(usize, isize, isize)>,
    c: Vec<f32>,
    sig: Vec<bool>,
    empty: Vec<bool>,
}

impl Lanes {
    /// The lanes of `tiles` ([`TILE`] columns each from the region's first,
    /// `cols` in all); `None` if a stencil's taps are not in that order
    /// (the tiles then run one at a time).
    fn new(tiles: &[St<'_>], cols: usize) -> Option<Self> {
        let key = |t: &Tap| (t.k, t.dy, t.dx);
        let mut parity = Vec::with_capacity(4);
        for p in 0..4 {
            let px = p % 2;
            let n = (cols + 1 - px) / 2;
            // The union, merged tile by tile (each list sorted and distinct).
            let mut taps: Vec<(usize, isize, isize)> = Vec::new();
            for st in tiles {
                let t = &st[p].taps;
                if t.windows(2).any(|w| key(&w[0]) >= key(&w[1])) {
                    return None;
                }
                if t.len() == taps.len() && t.iter().zip(&taps).all(|(a, b)| key(a) == *b) {
                    continue;
                }
                let mut merged = Vec::with_capacity(taps.len() + t.len());
                let (mut a, mut b) = (0, 0);
                while a < taps.len() || b < t.len() {
                    let next = match (taps.get(a), t.get(b).map(key)) {
                        (Some(&u), Some(v)) if u == v => {
                            a += 1;
                            b += 1;
                            u
                        }
                        (Some(&u), Some(v)) if u < v => {
                            a += 1;
                            u
                        }
                        (Some(&u), None) => {
                            a += 1;
                            u
                        }
                        (_, Some(v)) => {
                            b += 1;
                            v
                        }
                        (None, None) => unreachable!("one list left"),
                    };
                    merged.push(next);
                }
                taps = merged;
            }
            let mut c = vec![0f32; taps.len() * n];
            let mut sig = vec![false; taps.len() * n];
            let mut empty = vec![false; n];
            for (tt, st) in tiles.iter().enumerate() {
                // The tile's sites of this parity: lanes `i0..i1`.
                let i0 = (tt * TILE + 1).saturating_sub(px) / 2;
                let i1 = (((tt + 1) * TILE + 1 - px) / 2).min(n);
                if i0 >= i1 {
                    continue;
                }
                let st = &st[p];
                empty[i0..i1].fill(st.taps.is_empty());
                // Both in the same order: walk them together.
                let mut j = 0;
                for t in &st.taps {
                    while taps[j] != key(t) {
                        j += 1;
                    }
                    c[j * n + i0..j * n + i1].fill(t.c);
                    sig[j * n + i0..j * n + i1].fill(t.sig);
                }
            }
            let taps = taps.into_iter().map(|(k, dy, dx)| (k, dx, dy)).collect();
            parity.push(LaneParity {
                n,
                taps,
                c,
                sig,
                empty,
            });
        }
        #[cfg(test)]
        LANES_BUILT.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        Some(Self {
            parity: parity.try_into().ok()?,
        })
    }
}

/// [`Lanes`] built, for the tests to see them used.
#[cfg(test)]
static LANES_BUILT: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

/// One strip's tile stencils already solved ([`stencils_for`]), by
/// [`memo_key`]: in a group with many tiles under weights other than 1 (a
/// highlight group's dark tiles), neighbouring tiles often share their
/// weights, and their solves.
#[derive(Default)]
struct StencilMemo(std::cell::RefCell<HashMap<Vec<u64>, std::rc::Rc<[Stencil; 4]>>>);

/// Everything [`tile_stencils`] reads that differs from tile to tile: the
/// colour, the members' weights, and per member (as placed at the tile's
/// block centre) its gain and, at each of the tile's four parity sites,
/// the whole and fractional parts of its sample position exactly as
/// [`stencil`] computes them (`x + shift` rounds alike for every `x` of a
/// binade, so tiles far apart share them). Equal keys give equal stencils.
fn memo_key(here: &[Option<Src>], wts: &[f32], colour: usize, x0: usize, y0: usize) -> Vec<u64> {
    let mut key = Vec::with_capacity(3 + wts.len() + here.len() * 17);
    key.push(colour as u64);
    key.push(((x0 & 1) | ((y0 & 1) << 1)) as u64);
    key.extend(wts.iter().map(|v| u64::from(v.to_bits())));
    for s in here {
        let Some(s) = s else {
            key.push(u64::MAX);
            continue;
        };
        key.push(u64::from(s.inv.to_bits()));
        for p in 0..4usize {
            let (x, y) = ((x0 + p % 2) as isize, (y0 + p / 2) as isize);
            for (q, d) in [(x, s.shift[0]), (y, s.shift[1])] {
                let v = q as f64 + d;
                let i = v.floor();
                key.push((i as isize - q) as u64);
                key.push((v - i).to_bits());
            }
        }
    }
    key
}

/// Rebuild a group in place. `bufs[0..members]` are the members' buffers in
/// group order (the reference first), any further ones extra targets.
/// Virtual member `j` (at [`OUTPUT_OFFSETS`]`[j]`) is written into
/// `bufs[targets[j]]`. Each member's samples are read only before any
/// write can reach them (bands top to bottom, each band's writes delayed
/// until the next band has been computed).
#[allow(clippy::too_many_arguments)]
pub fn assemble(
    bufs: &mut [&mut [u16]],
    members: usize,
    targets: [usize; 4],
    l: &Layout,
    placed: &[Option<Placed>],
    noise: &NoiseModel,
    params: &Params,
    plan: Option<&RowPlan>,
) -> Outcome {
    assert_eq!(placed.len(), members);
    assert!(targets.iter().all(|&t| t < bufs.len()));
    let srcs = srcs_of(placed);
    let (w, h) = (l.w, l.h);
    let (rtx, rty) = (w.div_ceil(ROBUST_TILE), h.div_ceil(ROBUST_TILE));
    let mut out = Outcome {
        members,
        placed: srcs.iter().filter(|s| s.is_some()).count(),
        shifts: srcs.iter().map(|s| s.map(|s| s.shift)).collect(),
        ..Default::default()
    };
    // Pass A: the robustness weights, in two rounds: the second judges each
    // member against the others weighted by the first, so a member that
    // moved no longer spoils the others' estimates.
    // Every read below is of this copy of the members' samples as they
    // were, so the rebuilt values are written in place in any order and the
    // strips run in parallel (the copy is the frame's size per member; at
    // most ASSEMBLY_SLOTS groups hold one at a time).
    let _slot = AssemblySlot::take();
    let snap = {
        let views: Vec<&[u16]> = bufs.iter().map(|b| &**b).collect();
        Snap::take(&views[..members], l, plan.map(|p| &p.input[..]))
    };
    let tile_rows = plan.map(|p| &p.tile_rows[..]);
    let grid = {
        if params.robust {
            let first = check(&snap, &srcs, l, noise, params, None, tile_rows);
            let prior = weights_from(&first, &srcs, rtx, rty, false);
            let chi = check(&snap, &srcs, l, noise, params, Some(&prior), tile_rows);
            weights_from(&chi, &srcs, rtx, rty, true)
        } else {
            vec![vec![1f32; rtx * rty]; members]
        }
    };
    out.mean_weight = grid
        .iter()
        .map(|g| g.iter().sum::<f32>() / g.len().max(1) as f32)
        .collect();
    out.refused_tiles = grid
        .iter()
        .map(|g| g.iter().filter(|v| **v < 0.5).count() as f32 / g.len().max(1) as f32)
        .collect();

    // Pass B: green into a window of three bands, then red and blue.
    // The largest shift anywhere (a field is extreme at a corner).
    let corners = corners(w, h);
    let reach = largest_shift(&srcs, w, h) + 3;
    // Each member's largest field displacement, for the report.
    out.field_px = srcs
        .iter()
        .map(|s| {
            s.map_or(0.0, |s| {
                corners
                    .iter()
                    .map(|&(x, y)| {
                        let a = s.at(x, y).shift;
                        (a[0] - s.shift[0]).hypot(a[1] - s.shift[1])
                    })
                    .fold(0.0, f64::max)
            })
        })
        .collect();
    debug_assert!(
        TILE > reach + 3,
        "the delayed write-back needs bands past the reach"
    );
    let clip = l.clip();
    let bands = h.div_ceil(TILE);
    let tiles_x = w.div_ceil(TILE);
    let ctx = Ctx {
        l,
        srcs: &srcs,
        grid: &grid,
        rtx,
        rty,
        reach,
        clip,
        params,
        snap: &snap,
        tiles_x,
        bands,
    };
    // Strips of whole block rows, each with its own rolling window of green.
    let strips: Vec<(usize, usize)> = (0..bands)
        .step_by(STRIP_BANDS)
        .map(|s| (s, (s + STRIP_BANDS).min(bands)))
        .collect();
    // Each target's buffer cut where the next strip's writes begin, so each
    // strip owns the rows it writes (target `j` writes rows `oy` below).
    let mut owned: Vec<Vec<(usize, &mut [u16])>> = Vec::with_capacity(4);
    {
        let mut by_index: Vec<Option<&mut [u16]>> =
            bufs.iter_mut().map(|b| Some(&mut **b)).collect();
        for (j, &(_, oy)) in OUTPUT_OFFSETS.iter().enumerate() {
            let mut rest: &mut [u16] = by_index[targets[j]].take().expect("distinct targets");
            let mut row0 = 0usize;
            let mut parts = Vec::with_capacity(strips.len());
            for i in 0..strips.len() {
                if i + 1 == strips.len() {
                    parts.push((row0, std::mem::take(&mut rest)));
                    break;
                }
                let next = (l.ay as isize + (strips[i + 1].0 * TILE) as isize + oy) as usize;
                let (a, b) = std::mem::take(&mut rest).split_at_mut((next - row0) * l.stride);
                parts.push((row0, a));
                rest = b;
                row0 = next;
            }
            owned.push(parts);
        }
    }
    let mut per_strip: Vec<[(usize, &mut [u16]); 4]> = Vec::with_capacity(strips.len());
    {
        let mut columns: Vec<std::vec::IntoIter<(usize, &mut [u16])>> =
            owned.into_iter().map(|v| v.into_iter()).collect();
        for _ in 0..strips.len() {
            per_strip.push(std::array::from_fn(|j| {
                columns[j].next().expect("one part per strip")
            }));
        }
    }
    // A partial assembly runs only its plan's strips (each writes the same
    // values as in a whole one: it reads only the copy, over the plan's rows).
    let run: Vec<bool> = (0..strips.len())
        .map(|i| plan.is_none_or(|p| p.strips[i]))
        .collect();
    let cache = ctx.block_rows(&run);
    let results: Vec<StripStats> = strips
        .into_par_iter()
        .zip(per_strip)
        .enumerate()
        .filter(|(i, _)| run[*i])
        .map(|(_, ((s0, s1), outs))| run_strip(&ctx, &cache, s0, s1, outs))
        .collect();
    // The statistics in the order one pass top to bottom adds them.
    let (mut gsq, mut gsites) = (0f64, 0u64);
    let (mut rsq, mut bsq, mut csites, mut clipped) = (0f64, 0f64, 0u64, 0u64);
    for r in &results {
        for &(sq, n) in &r.green {
            gsq += sq;
            gsites += n;
        }
        for band in &r.colour {
            for &(rq, bq, n, nc) in band {
                rsq += rq;
                bsq += bq;
                csites += n;
                clipped += nc;
            }
        }
    }
    out.green_factor = gsq / gsites.max(1) as f64;
    out.red_factor = rsq / csites.max(1) as f64;
    out.blue_factor = bsq / csites.max(1) as f64;
    out.clipped = clipped;
    out.sites = csites;
    out
}

/// The members as the assembly reads them (the reference at shift 0, gain 1).
fn srcs_of(placed: &[Option<Placed>]) -> Vec<Option<Src>> {
    placed
        .iter()
        .enumerate()
        .map(|(k, p)| {
            if k == 0 {
                return Some(Src {
                    shift: [0.0, 0.0],
                    inv: 1.0,
                    field: None,
                });
            }
            p.map(|p| Src {
                shift: p.shift,
                inv: (1.0 / p.gain) as f32,
                field: p.field,
            })
        })
        .collect()
}

/// Where a member's placement is extreme: an affine field's at the frame's
/// corners, a row term's at a knot (both sides of the frame at each knot's
/// row; the corners come first).
fn corners(w: usize, h: usize) -> Vec<(f64, f64)> {
    let mut v = vec![
        (0.0, 0.0),
        (w as f64, 0.0),
        (0.0, h as f64),
        (w as f64, h as f64),
    ];
    for q in 1..ROW_KNOTS - 1 {
        let y = h as f64 * q as f64 / (ROW_KNOTS - 1) as f64;
        v.push((0.0, y));
        v.push((w as f64, y));
    }
    v
}

/// The largest shift of any member anywhere in a `w x h` frame, whole
/// photosites (rounded up).
fn largest_shift(srcs: &[Option<Src>], w: usize, h: usize) -> usize {
    let corners = corners(w, h);
    srcs.iter()
        .flatten()
        .flat_map(|s| corners.iter().map(|&(x, y)| s.at(x, y)))
        .map(|s| s.shift[0].abs().max(s.shift[1].abs()).ceil() as usize)
        .max()
        .unwrap_or(0)
}

/// What a partial assembly computes, in active rows: the strips it runs,
/// the rows of robustness tiles its weights need, and the rows of the
/// members it reads.
pub struct RowPlan {
    strips: Vec<bool>,
    tile_rows: Vec<bool>,
    input: Vec<bool>,
}

/// Rows of photosites one strip covers.
const STRIP_ROWS: usize = STRIP_BANDS * TILE;

impl RowPlan {
    /// The plan that writes, at every active row `want` marks and the row
    /// before it, the values a whole assembly writes (`shift`: the members'
    /// [`largest_shift`]).
    ///
    /// A strip reads the green of the bands on either side of its own, and
    /// the robustness weights at those bands' tile centres (bilinear: two
    /// rows of tiles); the weights at a tile take the minimum over the 3 x 3
    /// neighbouring tiles of a check whose second pass reads its first pass's
    /// weights in the same tile. Every read of the members' samples lies
    /// within `3 * shift + 16` rows of the band or tile it is for: a stencil
    /// reaches `shift + 3` rows from its site, the check's relative stencils
    /// `2 * shift + 3` from a member's photosite, itself `shift` from the
    /// site (rule: the assembly's `debug_assert` on `TILE`).
    fn new(w: usize, h: usize, shift: usize, want: &[bool]) -> Self {
        let _ = w;
        let bands = h.div_ceil(TILE);
        let rty = h.div_ceil(ROBUST_TILE);
        let mut strips = vec![false; bands.div_ceil(STRIP_BANDS)];
        for (y, _) in want
            .iter()
            .enumerate()
            .filter(|(_, v)| **v)
            .take_while(|(y, _)| *y < h)
        {
            strips[y / STRIP_ROWS] = true;
            if y > 0 {
                strips[(y - 1) / STRIP_ROWS] = true;
            }
        }
        let mut grid = vec![false; rty];
        for (s, _) in strips.iter().enumerate().filter(|(_, v)| **v) {
            let (b0, b1) = (s * STRIP_BANDS, ((s + 1) * STRIP_BANDS).min(bands));
            for band in b0.saturating_sub(1)..(b1 + 1).min(bands) {
                let cy = (band * TILE + TILE / 2) as f64;
                let v = (cy / ROBUST_TILE as f64 - 0.5).clamp(0.0, (rty - 1) as f64);
                let t = v.floor() as usize;
                grid[t] = true;
                grid[(t + 1).min(rty - 1)] = true;
            }
        }
        let tile_rows: Vec<bool> = (0..rty)
            .map(|t| {
                grid[t.saturating_sub(1)..(t + 2).min(rty)]
                    .iter()
                    .any(|v| *v)
            })
            .collect();
        let margin = (3 * shift + 16) as isize;
        let mut input = vec![false; h];
        let mut mark = |a: isize, b: isize| {
            for y in (a - margin).max(0)..(b + margin).min(h as isize) {
                input[y as usize] = true;
            }
        };
        for (s, _) in strips.iter().enumerate().filter(|(_, v)| **v) {
            let (b0, b1) = (s * STRIP_BANDS, ((s + 1) * STRIP_BANDS).min(bands));
            mark(
                (b0.saturating_sub(1) * TILE) as isize,
                ((b1 + 1) * TILE) as isize,
            );
        }
        for (t, _) in tile_rows.iter().enumerate().filter(|(_, v)| **v) {
            mark((t * ROBUST_TILE) as isize, ((t + 1) * ROBUST_TILE) as isize);
        }
        Self {
            strips,
            tile_rows,
            input,
        }
    }

    /// Active rows `0..=h` at which the virtual group the plan writes holds a
    /// whole assembly's values in every member, given the rows `decoded` in
    /// every input: virtual member 1 (and any member at row offset 0) is
    /// written at its strips' rows, the members at row offset 1 one row lower;
    /// a row no assembly writes keeps its decoded samples.
    fn exact_rows(&self, h: usize, decoded: impl Fn(usize) -> bool) -> Vec<bool> {
        let run = |y: usize| y < h && self.strips[y / STRIP_ROWS];
        (0..=h)
            .map(|y| {
                let zero = if y < h { run(y) } else { decoded(y) };
                let one = if y == 0 { decoded(0) } else { run(y - 1) };
                zero && one
            })
            .collect()
    }
}

/// The input rows (one flag per buffer row) a partial assembly of `first`'s
/// group needs for the buffer rows `want`, from the members' fits and
/// fields alone (so before the members are decoded), and the plan.
pub fn row_plan(
    first: &strehl_raw::Frame,
    fits: &[MemberFit],
    fields: &[Option<Field>],
    sign: f64,
    want: &[bool],
) -> (RowPlan, Vec<bool>) {
    let l = Layout::of(first);
    // The members as `placements` places them, but for the geometry test
    // (a member it refuses there is not read at all).
    let placed: Vec<Option<Placed>> = std::iter::once(None)
        .chain(
            fits.iter()
                .enumerate()
                .map(|(k, f)| place(f, fields.get(k).copied().flatten(), sign)),
        )
        .collect();
    let shift = largest_shift(&srcs_of(&placed), l.w, l.h);
    let active: Vec<bool> = (0..l.h)
        .map(|y| want.get(l.ay + y).copied().unwrap_or(false))
        .collect();
    let plan = RowPlan::new(l.w, l.h, shift, &active);
    // Rows outside the active area are not read by the assembly; those
    // wanted are decoded as they are.
    let mut buffer: Vec<bool> = (0..want.len().max(l.buffer_height))
        .map(|b| want.get(b).copied().unwrap_or(false) && (b < l.ay || b >= l.ay + l.h))
        .collect();
    for (y, v) in plan.input.iter().enumerate() {
        buffer[l.ay + y] = *v;
    }
    (plan, buffer)
}

/// [`assemble_group`] over only what `plan` covers ([`row_plan`]): the
/// virtual group's values equal the whole assembly's at the buffer rows the
/// returned flags mark (`decoded`: the buffer rows every input holds). The
/// outcome's statistics are of the plan's strips only and are not the
/// frame's; nothing is reported or recorded.
#[allow(clippy::too_many_arguments)]
pub fn assemble_group_rows(
    first: &mut strehl_raw::Frame,
    members: Vec<strehl_raw::Frame>,
    fits: &[MemberFit],
    fields: &[Option<Field>],
    sign: f64,
    noise: &NoiseModel,
    params: &Params,
    plan: &RowPlan,
    decoded: &[bool],
) -> Result<([strehl_raw::Frame; 3], Vec<bool>), Vec<strehl_raw::Frame>> {
    if members.len() != 3 {
        return Err(members);
    }
    let l = Layout::of(first);
    let held = |b: usize| decoded.get(b).copied().unwrap_or(false);
    if (0..l.h).any(|y| plan.input[y] && !held(l.ay + y)) {
        return Err(members);
    }
    let (_, three, _) = assemble_group_with(
        first,
        members,
        fits,
        fields,
        sign,
        noise,
        params,
        Some(plan),
    )?;
    let exact = plan.exact_rows(l.h, |y| held(l.ay + y));
    let valid = (0..decoded.len())
        .map(|b| {
            held(b)
                && match b.checked_sub(l.ay) {
                    Some(y) if y <= l.h => exact[y],
                    _ => true,
                }
        })
        .collect();
    Ok((three, valid))
}

/// Bands per strip: one block row, so a strip builds the block stencils of
/// its own row and the next.
const STRIP_BANDS: usize = BLOCK / TILE;

/// Groups assembled at once in the process: each holds a copy of its
/// members' samples, and one alone already uses every core. Threads of a
/// shared pool go over the number rather than wait ([`AssemblySlot::take`]).
const ASSEMBLY_SLOTS: usize = 2;

/// One of [`ASSEMBLY_SLOTS`], held for an assembly.
struct AssemblySlot;

fn slots() -> &'static (Mutex<usize>, std::sync::Condvar) {
    static SLOTS: OnceLock<(Mutex<usize>, std::sync::Condvar)> = OnceLock::new();
    SLOTS.get_or_init(|| (Mutex::new(0), std::sync::Condvar::new()))
}

impl AssemblySlot {
    /// Waits for a free slot only where a thread may wait
    /// ([`crate::highlight_fusion::thread_may_wait`]). An assembly holds its
    /// slot over parallel loops, and a pool's thread that waits in one of
    /// them may begin another group: waiting here for the slot under its own
    /// stack, it would never wake. It goes on at once instead and is counted,
    /// over the number if need be.
    fn take() -> Self {
        let may_wait = crate::highlight_fusion::thread_may_wait();
        let (m, cv) = slots();
        let mut n = m.lock().unwrap();
        while may_wait && *n >= ASSEMBLY_SLOTS {
            n = cv.wait(n).unwrap();
        }
        *n += 1;
        Self
    }
}

impl Drop for AssemblySlot {
    fn drop(&mut self) {
        let (m, cv) = slots();
        *m.lock().unwrap() -= 1;
        cv.notify_one();
    }
}

/// What both kinds of slot must do; `pixel-shift-exact.rs` runs it on its own.
#[cfg(test)]
pub(crate) mod slot_tests {
    use std::sync::atomic::{AtomicBool, Ordering::SeqCst};
    use std::sync::mpsc::{Receiver, channel};
    use std::time::{Duration, Instant};

    const LONG: Duration = Duration::from_secs(10);

    fn aside(f: impl FnOnce() + Send + 'static) -> Receiver<()> {
        let (tx, rx) = channel();
        std::thread::spawn(move || {
            f();
            let _ = tx.send(());
        });
        rx
    }

    fn pool(threads: usize) -> rayon::ThreadPool {
        let pool = rayon::ThreadPoolBuilder::new().num_threads(threads);
        pool.build().expect("a pool")
    }

    fn until(flag: &AtomicBool) {
        let begun = Instant::now();
        while !flag.load(SeqCst) && begun.elapsed() < LONG / 2 {
            std::thread::yield_now();
        }
    }

    /// The standstill itself: a group holds the last slot and waits, in a
    /// loop of its own, for a piece that another thread runs. Meanwhile its
    /// thread begins a second group, which that piece put into the pool.
    fn begin_one_group_inside_another<S>(take: fn() -> S) {
        let (stolen, begun) = (AtomicBool::new(false), AtomicBool::new(false));
        pool(2).scope(|s| {
            let _first = take();
            rayon::join(
                || until(&stolen),
                || {
                    stolen.store(true, SeqCst);
                    s.spawn(|_| {
                        begun.store(true, SeqCst);
                        let _second = take();
                    });
                    until(&begun);
                },
            );
        });
    }

    /// With every slot taken a plain thread and a decoder's own pool of one
    /// wait; a shared pool's thread goes on; and no group waits for itself.
    /// Every slot is given back before a failure is told, so that no other
    /// test waits for one.
    pub(crate) fn hold<S: 'static>(take: fn() -> S, slots: usize) {
        let mut held: Vec<S> = (0..slots).map(|_| take()).collect();
        let pooled = aside(move || pool(1).install(|| drop(take())));
        let went_on = pooled.recv_timeout(LONG).is_ok();
        let plain = aside(move || drop(take()));
        let private = aside(move || {
            pool(1).install(|| crate::highlight_fusion::as_private_pool(|| drop(take())))
        });
        let short = Duration::from_millis(300);
        let waited = plain.recv_timeout(short).is_err() && private.recv_timeout(short).is_err();
        held.pop();
        let woke = plain.recv_timeout(LONG).is_ok() && private.recv_timeout(LONG).is_ok();
        let nested = aside(move || begin_one_group_inside_another(take));
        let ended = nested.recv_timeout(LONG).is_ok();
        drop(held);
        assert!(went_on, "a thread of a shared pool waited for a slot");
        assert!(waited, "the number of groups at once no longer holds");
        assert!(woke, "a slot was given back and nobody woke");
        assert!(ended, "a group waits for a slot that its own stack holds");
    }

    #[test]
    fn a_pools_thread_never_waits_for_an_assembly_slot() {
        hold(super::AssemblySlot::take, super::ASSEMBLY_SLOTS);
    }
}

/// The members' samples by colour, two to a row each: `g` the greens and
/// `c` the reds (even rows) and blues (odd rows), at `y * w2 + x / 2` in
/// active coordinates. A stencil's taps of one colour then read runs of
/// consecutive values for the sites of one parity.
struct Snap {
    w2: usize,
    g: Vec<Vec<u16>>,
    c: Vec<Vec<u16>>,
}

impl Snap {
    /// The members' copy, of the active rows `rows` marks (`None`: every
    /// row; the others are left zero and must not be read).
    fn take(views: &[&[u16]], l: &Layout, rows: Option<&[bool]>) -> Self {
        let w2 = l.w.div_ceil(2);
        let split = |v: &[u16]| -> (Vec<u16>, Vec<u16>) {
            let mut g = vec![0u16; l.h * w2];
            let mut c = vec![0u16; l.h * w2];
            // Blocks of 64 rows a task, rows in turn within one.
            const ROWS: usize = 64;
            g.par_chunks_mut(w2 * ROWS)
                .zip(c.par_chunks_mut(w2 * ROWS))
                .enumerate()
                .flat_map_iter(|(b, (gb, cb))| {
                    gb.chunks_mut(w2)
                        .zip(cb.chunks_mut(w2))
                        .enumerate()
                        .map(move |(r, rows)| (b * ROWS + r, rows))
                })
                .for_each(|(y, (gr, cr))| {
                    if rows.is_some_and(|r| !r[y]) {
                        return;
                    }
                    let i0 = l.index(0, y as isize);
                    let row = &v[i0..i0 + l.w];
                    // Row parity decides which column parity is green.
                    let (gp, cp) = if y % 2 == 0 { (1, 0) } else { (0, 1) };
                    for (i, s) in gr.iter_mut().enumerate() {
                        if let Some(&x) = row.get(2 * i + gp) {
                            *s = x;
                        }
                    }
                    for (i, s) in cr.iter_mut().enumerate() {
                        if let Some(&x) = row.get(2 * i + cp) {
                            *s = x;
                        }
                    }
                });
            (g, c)
        };
        let (g, c) = views.par_iter().map(|v| split(v)).unzip();
        Self { w2, g, c }
    }

    /// Member `k`'s sample at active `(x, y)` (inside the active area).
    #[inline]
    fn at(&self, k: usize, x: isize, y: isize) -> u16 {
        let i = y as usize * self.w2 + (x as usize >> 1);
        if (x + y) & 1 == 1 {
            self.g[k][i]
        } else {
            self.c[k][i]
        }
    }
}

/// What every strip reads.
struct Ctx<'a> {
    l: &'a Layout,
    srcs: &'a [Option<Src>],
    grid: &'a [Vec<f32>],
    rtx: usize,
    rty: usize,
    reach: usize,
    clip: f32,
    params: &'a Params,
    snap: &'a Snap,
    tiles_x: usize,
    bands: usize,
}

impl Ctx<'_> {
    fn interior(&self, x0: usize, y0: usize) -> bool {
        let (w, h, r) = (self.l.w, self.l.h, self.reach);
        x0 >= r && x0 + TILE + r <= w && y0 >= r && y0 + TILE + r <= h
    }

    /// The stencils of block row `row`, every member at weight 1.
    fn block_row(&self, row: usize) -> Vec<BlockSet> {
        let (w, h) = (self.l.w, self.l.h);
        let ones = vec![1f32; self.srcs.len()];
        (0..w.div_ceil(BLOCK))
            .into_par_iter()
            .map(|bx| {
                let (x0, y0) = (bx * BLOCK, row * BLOCK);
                let c = block_centre(x0, y0, w, h);
                [0, 1, 2]
                    .map(|colour| tile_stencils(self.srcs, &ones, colour, x0, y0, c, self.params))
            })
            .collect()
    }

    /// Every block row's stencils the strips `run` (flags per strip) read:
    /// each strip's own, the one above (its first band's green window) and
    /// the one below (its last band's). Each built once, side by side.
    fn block_rows(&self, run: &[bool]) -> HashMap<usize, Vec<BlockSet>> {
        let last = (self.bands - 1) * TILE / BLOCK;
        let mut rows: Vec<usize> = (0..run.len())
            .filter(|&s| run[s])
            .flat_map(|s| s.saturating_sub(1)..=(s + 1).min(last))
            .collect();
        rows.sort_unstable();
        rows.dedup();
        rows.into_par_iter()
            .map(|r| (r, self.block_row(r)))
            .collect()
    }

    /// The tiles of band row `y0` grouped as their stencils allow: a whole
    /// block when every tile of it is interior (at weight 1 they share the
    /// block's cached stencils, else each has its own, run side by side as
    /// [`Lanes`]), else one tile at a time with its members' weights.
    fn regions(&self, y0: usize) -> Vec<Region> {
        let w = self.l.w;
        let per_block = BLOCK / TILE;
        let mut out = Vec::new();
        for bx in 0..w.div_ceil(BLOCK) {
            let first = bx * per_block;
            let last = ((bx + 1) * per_block).min(self.tiles_x);
            let wts: Vec<Vec<f32>> = (first..last)
                .map(|ti| {
                    weights_at(
                        self.grid,
                        self.rtx,
                        self.rty,
                        (ti * TILE + TILE / 2) as f64,
                        (y0 + TILE / 2) as f64,
                    )
                })
                .collect();
            let x0 = first * TILE;
            if (first..last).all(|ti| self.interior(ti * TILE, y0)) {
                let ones = wts.iter().all(|v| v.iter().all(|x| *x == 1.0));
                out.push(Region {
                    x0,
                    cols: (last * TILE).min(w) - x0,
                    wts: if ones { Vec::new() } else { wts },
                    inner: true,
                });
            } else {
                for (ti, wv) in (first..last).zip(wts) {
                    let x0 = ti * TILE;
                    out.push(Region {
                        x0,
                        cols: TILE.min(w - x0),
                        wts: vec![wv],
                        inner: self.interior(x0, y0),
                    });
                }
            }
        }
        out
    }

    /// A region's stencils of `colour`: its block's, or each tile's.
    fn region_stencils<'c>(
        &self,
        cache: &'c HashMap<usize, Vec<BlockSet>>,
        memo: &StencilMemo,
        colour: usize,
        y0: usize,
        r: &Region,
    ) -> Vec<St<'c>> {
        if r.wts.is_empty() {
            return vec![St::Block(&cache[&(y0 / BLOCK)][r.x0 / BLOCK][colour])];
        }
        r.wts
            .iter()
            .enumerate()
            .map(|(t, wv)| {
                stencils_for(
                    cache,
                    memo,
                    self.srcs,
                    wv,
                    colour,
                    (r.x0 + t * TILE, y0),
                    (self.l.w, self.l.h),
                    self.params,
                )
            })
            .collect()
    }

    /// Green over band `band`'s rows into `dst` (`TILE * w`, NaN past the
    /// frame), and the sum of its sites' `sum c^2` and their count.
    fn green_band(
        &self,
        cache: &HashMap<usize, Vec<BlockSet>>,
        memo: &StencilMemo,
        band: usize,
        dst: &mut [f32],
    ) -> (f64, u64) {
        let l = self.l;
        let (w, h) = (l.w, l.h);
        let y0 = band * TILE;
        let rows = TILE.min(h - y0);
        dst.fill(f32::NAN);
        let (mut sq, mut sites) = (0f64, 0u64);
        // Region by region in turn: the strips are the parallel unit (finer
        // tasks cost several times the work in scheduling and fresh
        // buffers: 7.5 CPU-seconds an assembly on 32 threads against 2.0 on
        // one, MEASURED 2026-11-29).
        for r in self.regions(y0) {
            let st = self.region_stencils(cache, memo, 1, y0, &r);
            let lanes = if st.len() > 1 && self.params.lanes {
                Lanes::new(&st, r.cols)
            } else {
                None
            };
            for (x0, cols, s) in parts_of(&r, &st, lanes.is_some()) {
                let (vals, tiles) =
                    self.green_region(s, lanes.as_ref(), x0, cols, y0, rows, r.inner);
                for yy in 0..rows {
                    dst[yy * w + x0..yy * w + x0 + cols]
                        .copy_from_slice(&vals[yy * cols..(yy + 1) * cols]);
                }
                for (s, n) in tiles {
                    sq += s;
                    sites += n;
                }
            }
        }
        (sq, sites)
    }

    /// Green over one region (`rows x cols` from `(x0, y0)`), and per tile of
    /// it, in order, its sites' `sum c^2` and count (each tile summed from
    /// zero, row by row, as one tile at a time sums it). `st` holds the
    /// region's one stencil set, or with `lanes` (an interior region) each
    /// tile's.
    #[allow(clippy::too_many_arguments)]
    fn green_region(
        &self,
        st: &[St<'_>],
        lanes: Option<&Lanes>,
        x0: usize,
        cols: usize,
        y0: usize,
        rows: usize,
        inner: bool,
    ) -> (Vec<f32>, Vec<(f64, u64)>) {
        #[cfg(target_arch = "x86_64")]
        if wide() {
            // SAFETY: the CPU reports the features the copy is compiled for.
            return unsafe { self.green_region_wide(st, lanes, x0, cols, y0, rows, inner) };
        }
        self.green_region_impl(st, lanes, x0, cols, y0, rows, inner)
    }

    #[cfg(target_arch = "x86_64")]
    #[target_feature(enable = "avx512f,avx512vl,avx2")]
    #[allow(clippy::too_many_arguments)]
    unsafe fn green_region_wide(
        &self,
        st: &[St<'_>],
        lanes: Option<&Lanes>,
        x0: usize,
        cols: usize,
        y0: usize,
        rows: usize,
        inner: bool,
    ) -> (Vec<f32>, Vec<(f64, u64)>) {
        self.green_region_impl(st, lanes, x0, cols, y0, rows, inner)
    }

    #[inline(always)]
    #[allow(clippy::too_many_arguments)]
    fn green_region_impl(
        &self,
        st: &[St<'_>],
        lanes: Option<&Lanes>,
        x0: usize,
        cols: usize,
        y0: usize,
        rows: usize,
        inner: bool,
    ) -> (Vec<f32>, Vec<(f64, u64)>) {
        let l = self.l;
        let (w, h) = (l.w, l.h);
        let (clip, black, wb) = (self.clip, l.black, l.wb[1]);
        let snap = self.snap;
        let mut vals = vec![f32::NAN; rows * cols];
        // A tile's own stencils (`tt` counted from the region's first).
        let own = |tt: usize| -> &[Stencil; 4] { &st[if st.len() == 1 { 0 } else { tt }] };
        if let Some(lanes) = lanes {
            // As below, each site with its own tile's coefficients.
            let mut acc = [0f32; BLOCK / 2];
            let mut nan = [false; BLOCK / 2];
            for yy in 0..rows {
                let y = (y0 + yy) as isize;
                for px in 0..2 {
                    let lp = &lanes.parity[(yy % 2) * 2 + px];
                    let n = lp.n;
                    let (acc, nan) = (&mut acc[..n], &mut nan[..n]);
                    acc.fill(0.0);
                    nan.copy_from_slice(&lp.empty);
                    for (j, &(k, dx, dy)) in lp.taps.iter().enumerate() {
                        let x = (x0 + px) as isize + dx;
                        let i = (y + dy) as usize * snap.w2 + (x as usize >> 1);
                        let src = &snap.g[k][i..i + n];
                        let (cs, sg) = (&lp.c[j * n..(j + 1) * n], &lp.sig[j * n..(j + 1) * n]);
                        for ((((a, z), &v), &c), &s) in
                            acc.iter_mut().zip(nan.iter_mut()).zip(src).zip(cs).zip(sg)
                        {
                            let v = f32::from(v) - black;
                            let ok = v < clip;
                            *a += if ok { c * v } else { 0.0 };
                            *z |= !ok & s;
                        }
                    }
                    for i in 0..n {
                        vals[yy * cols + px + 2 * i] = if nan[i] { f32::NAN } else { acc[i] * wb };
                    }
                }
            }
        } else if inner {
            let st = own(0);
            // Per row and column parity, tap by tap over that parity's
            // sites: each site adds its taps in the stencil's order, as one
            // site at a time would, so the sums are the same.
            let mut acc = [0f32; BLOCK / 2];
            let mut nan = [false; BLOCK / 2];
            for yy in 0..rows {
                let y = (y0 + yy) as isize;
                for px in 0..2 {
                    let n = (cols + 1 - px) / 2;
                    let s = &st[(yy % 2) * 2 + px];
                    let (acc, nan) = (&mut acc[..n], &mut nan[..n]);
                    acc.fill(0.0);
                    nan.fill(s.taps.is_empty());
                    for t in &s.taps {
                        let x = (x0 + px) as isize + t.dx;
                        let i = (y + t.dy) as usize * snap.w2 + (x as usize >> 1);
                        let src = &snap.g[t.k][i..i + n];
                        let (c, sig) = (t.c, t.sig);
                        for ((a, z), &v) in acc.iter_mut().zip(nan.iter_mut()).zip(src) {
                            let v = f32::from(v) - black;
                            let ok = v < clip;
                            *a += if ok { c * v } else { 0.0 };
                            *z |= !ok & sig;
                        }
                    }
                    for i in 0..n {
                        vals[yy * cols + px + 2 * i] = if nan[i] { f32::NAN } else { acc[i] * wb };
                    }
                }
            }
        } else {
            let st = own(0);
            for yy in 0..rows {
                let y = (y0 + yy) as isize;
                for xx in 0..cols {
                    let x = (x0 + xx) as isize;
                    let s = &st[(yy % 2) * 2 + xx % 2];
                    let mut acc = 0f32;
                    let mut nan = s.taps.is_empty();
                    for t in &s.taps {
                        let v = f32::from(snap.at(t.k, reflect(x + t.dx, w), reflect(y + t.dy, h)))
                            - black;
                        if !(v < clip) {
                            if t.sig {
                                nan = true;
                                break;
                            }
                            continue;
                        }
                        acc += t.c * v;
                    }
                    vals[yy * cols + xx] = if nan { f32::NAN } else { acc * wb };
                }
            }
        }
        let tiles = (0..cols.div_ceil(TILE))
            .map(|tt| {
                let tcols = TILE.min(cols - tt * TILE);
                let st = own(tt);
                let mut sq = 0f64;
                let mut sites = 0u64;
                for yy in 0..rows {
                    for xx in 0..tcols {
                        sq += f64::from(st[(yy % 2) * 2 + xx % 2].sq);
                        sites += 1;
                    }
                }
                (sq, sites)
            })
            .collect();
        (vals, tiles)
    }
}

/// A region's parts as they run: the whole region (its one stencil set, or
/// its tiles' side by side when `lanes`), else each tile alone. Per part:
/// first column, width and its stencils.
fn parts_of<'r, 's>(
    r: &Region,
    st: &'r [St<'s>],
    lanes: bool,
) -> Vec<(usize, usize, &'r [St<'s>])> {
    if st.len() == 1 || lanes {
        return vec![(r.x0, r.cols, st)];
    }
    st.chunks(1)
        .enumerate()
        .map(|(t, s)| (r.x0 + t * TILE, TILE.min(r.cols - t * TILE), s))
        .collect()
}

/// A run of a band's columns done as one ([`Ctx::regions`]): `cols` from
/// `x0`. `wts` is empty for a block of tiles sharing its cached stencils,
/// else holds each tile's members' weights ([`TILE`] columns a tile);
/// `inner`: every tile is interior.
struct Region {
    x0: usize,
    cols: usize,
    wts: Vec<Vec<f32>>,
    inner: bool,
}

/// A strip's statistics: per band of it, green's `(sum c^2, sites)` and per
/// tile red's and blue's `sum c^2`, the sites and those clipped.
struct StripStats {
    green: Vec<(f64, u64)>,
    colour: Vec<Vec<(f64, f64, u64, u64)>>,
}

/// One member's colour differences and plain colours over a band's rows,
/// at its red and blue photosites (`(y - qa) * w2 + x / 2`); NaN where the
/// sample is pinned.
struct DPlane {
    qa: isize,
    rows: usize,
    d: Vec<f32>,
    p: Vec<f32>,
}

/// Bands `s0..s1`: green into a window of three bands, then red and blue,
/// each band written into `outs` (target `j`'s rows from buffer row
/// `outs[j].0`) as soon as it is done.
fn run_strip(
    ctx: &Ctx<'_>,
    cache: &HashMap<usize, Vec<BlockSet>>,
    s0: usize,
    s1: usize,
    mut outs: [(usize, &mut [u16]); 4],
) -> StripStats {
    let l = ctx.l;
    let (w, h) = (l.w, l.h);
    let srcs = ctx.srcs;
    let clip = ctx.clip;
    let w2 = ctx.snap.w2;
    let mut stats = StripStats {
        green: Vec::new(),
        colour: Vec::new(),
    };
    // Tiles of this strip that share a solve share it.
    let memo = StencilMemo::default();
    // Window slot `i` holds band `b - 1 + i` while band `b` is done.
    let mut gwin = vec![f32::NAN; 3 * TILE * w];
    // Each member's colour-difference buffers, reused band to band.
    let mut spare: Vec<(Vec<f32>, Vec<f32>)> = vec![Default::default(); srcs.len()];
    for (slot, band) in [
        (0usize, s0.checked_sub(1)),
        (1, Some(s0)),
        (2, Some(s0 + 1)),
    ] {
        let Some(band) = band.filter(|b| *b < ctx.bands) else {
            continue;
        };
        let (sq, n) = ctx.green_band(
            cache,
            &memo,
            band,
            &mut gwin[slot * TILE * w..(slot + 1) * TILE * w],
        );
        if band >= s0 && band < s1 {
            stats.green.push((sq, n));
        }
    }
    for b in s0..s1 {
        let y0 = b * TILE;
        let rows = TILE.min(h - y0);
        if b > s0 {
            gwin.copy_within(TILE * w.., 0);
            if b + 1 < ctx.bands {
                let (sq, n) = ctx.green_band(cache, &memo, b + 1, &mut gwin[2 * TILE * w..]);
                if b + 1 < s1 {
                    stats.green.push((sq, n));
                }
            } else {
                gwin[2 * TILE * w..].fill(f32::NAN);
            }
        }
        let wrow_lo = (b as isize - 1) * TILE as isize;
        let g_at = |x: isize, y: isize| -> f32 {
            let yc = y.clamp(0, h as isize - 1).clamp(
                wrow_lo.max(0),
                (wrow_lo + 3 * TILE as isize - 1).min(h as isize - 1),
            );
            let xc = x.clamp(0, w as isize - 1);
            gwin[((yc - wrow_lo) as usize) * w + xc as usize]
        };
        let win_lo = wrow_lo.max(0);
        let win_hi = (wrow_lo + 3 * TILE as isize - 1).min(h as isize - 1);
        // Each member's red and blue photosites over the rows this band
        // reads: the colour difference (the sample less the rebuilt green at
        // its scene point) and the plain sample, gain-corrected and
        // white-balanced. A pinned sample is NaN in both; a pinned green
        // makes only the difference NaN.
        let dplanes: Vec<Option<DPlane>> = srcs
            .iter()
            .zip(std::mem::take(&mut spare))
            .enumerate()
            .map(|(k, (s, (mut d, mut p)))| {
                let s = (*s)?;
                let ys = [0.0, w as f64]
                    .map(|x| [y0 as f64, (y0 + rows) as f64].map(|y| s.at(x, y).shift[1]));
                let lo = ys.iter().flatten().copied().fold(f64::INFINITY, f64::min);
                let hi = ys
                    .iter()
                    .flatten()
                    .copied()
                    .fold(f64::NEG_INFINITY, f64::max);
                let qa = (y0 as isize + lo.floor() as isize - 3).clamp(0, h as isize - 1);
                let qb = ((y0 + rows) as isize + hi.floor() as isize + 3).clamp(0, h as isize - 1);
                let n = (qb - qa + 1) as usize;
                // The previous band's buffers, refilled (no fresh pages).
                d.clear();
                d.resize(n * w2, f32::NAN);
                p.clear();
                p.resize(n * w2, f32::NAN);
                d.chunks_mut(w2)
                    .zip(p.chunks_mut(w2))
                    .enumerate()
                    .for_each(|(r, (drow, prow))| {
                        let qy = qa + r as isize;
                        let mut qx = qy.rem_euclid(2);
                        let scene_y = (qy as f64 - s.shift[1]).clamp(0.0, (h - 1) as f64) as usize;
                        // Block by block: the member's placement is that of
                        // the block's centre, so within a block the scene
                        // point's offset and weights are constant and, away
                        // from the window's and frame's edges, the loop reads
                        // consecutive values without a clamp.
                        let c = cfa_colour(qx, qy);
                        let wbc = l.wb[c];
                        let crow = &ctx.snap.c[k][qy as usize * w2..(qy as usize + 1) * w2];
                        while (qx as usize) < w {
                            let seg = qx as usize / BLOCK;
                            let cb = block_centre(seg * BLOCK, scene_y, w, h);
                            let here = s.at(cb.0, cb.1);
                            let (px0, py0) = (-here.shift[0], -here.shift[1]);
                            let (fxx, fyy) = (px0.floor(), py0.floor());
                            let fx = (px0 - fxx) as f32;
                            let fy2 = (py0 - fyy) as f32;
                            let ix = fxx as isize;
                            let iy = fyy as isize;
                            let end = ((seg + 1) * BLOCK).min(w) as isize;
                            let n = ((end - qx + 1) / 2) as usize;
                            let last = qx + 2 * (n as isize - 1);
                            let gy = qy + iy;
                            let fast = gy >= win_lo
                                && gy < win_hi
                                && qx + ix >= 0
                                && last + ix + 1 < w as isize;
                            let i0 = qx as usize >> 1;
                            if fast {
                                let base = (gy - wrow_lo) as usize * w + (qx + ix) as usize;
                                let r0 = &gwin[base..base + 2 * n];
                                let r1 = &gwin[base + w..base + w + 2 * n];
                                let src = &crow[i0..i0 + n];
                                let (dd, pp) = (&mut drow[i0..i0 + n], &mut prow[i0..i0 + n]);
                                dplane_run(
                                    dd,
                                    pp,
                                    src,
                                    (r0, r1),
                                    [l.black, fx, fy2, wbc, s.inv, clip],
                                );
                                qx = last + 2;
                                continue;
                            }
                            while qx < end {
                                let v = f32::from(crow[qx as usize >> 1]) - l.black;
                                if v < clip {
                                    let (gx, gy) = (qx + ix, qy + iy);
                                    let (g00, g10, g01, g11) = if gx >= 0
                                        && gx + 1 < w as isize
                                        && gy >= win_lo
                                        && gy < win_hi
                                    {
                                        let i = (gy - wrow_lo) as usize * w + gx as usize;
                                        (gwin[i], gwin[i + 1], gwin[i + w], gwin[i + w + 1])
                                    } else {
                                        (
                                            g_at(gx, gy),
                                            g_at(gx + 1, gy),
                                            g_at(gx, gy + 1),
                                            g_at(gx + 1, gy + 1),
                                        )
                                    };
                                    let top = g00 * (1.0 - fx) + g10 * fx;
                                    let bottom = g01 * (1.0 - fx) + g11 * fx;
                                    let g = top * (1.0 - fy2) + bottom * fy2;
                                    let plain = wbc * v * s.inv;
                                    let i = qx as usize >> 1;
                                    drow[i] = plain - g;
                                    prow[i] = plain;
                                }
                                qx += 2;
                            }
                        }
                    });
                Some(DPlane { qa, rows: n, d, p })
            })
            .collect();
        let gw = GWin {
            g: &gwin,
            wrow_lo,
            w,
            h,
        };
        type Part = (usize, usize, [Vec<u16>; 4], Vec<ColourStats>);
        let mut parts: Vec<Part> = Vec::new();
        for r in ctx.regions(y0) {
            let rs = ctx.region_stencils(cache, &memo, 0, y0, &r);
            let bs = ctx.region_stencils(cache, &memo, 2, y0, &r);
            let lanes = if rs.len() > 1 && ctx.params.lanes {
                Lanes::new(&rs, r.cols).zip(Lanes::new(&bs, r.cols))
            } else {
                None
            };
            let lanes_ref = lanes.as_ref().map(|(a, b)| (a, b));
            for ((x0, cols, rp), (_, _, bp)) in parts_of(&r, &rs, lanes.is_some())
                .into_iter()
                .zip(parts_of(&r, &bs, lanes.is_some()))
            {
                let (vals, st) = colour_region(
                    ctx,
                    &dplanes,
                    &gw,
                    rp,
                    bp,
                    lanes_ref,
                    (x0, cols),
                    (y0, rows),
                    r.inner,
                );
                parts.push((x0, cols, vals, st));
            }
        }
        let mut band_stats = Vec::with_capacity(ctx.tiles_x);
        for (x0, cols, vals, st) in parts {
            for (j, (ox, oy)) in OUTPUT_OFFSETS.iter().enumerate() {
                let (row0, dst) = &mut outs[j];
                for yy in 0..rows {
                    let i0 =
                        l.index((x0 as isize) + ox, (y0 + yy) as isize + oy) - *row0 * l.stride;
                    dst[i0..i0 + cols].copy_from_slice(&vals[j][yy * cols..(yy + 1) * cols]);
                }
            }
            band_stats.extend(st);
        }
        stats.colour.push(band_stats);
        spare = dplanes
            .into_iter()
            .map(|o| o.map_or_else(Default::default, |dp| (dp.d, dp.p)))
            .collect();
    }
    stats
}

/// One block segment of a member's colour differences and plain colours
/// away from every edge: each red or blue photosite less the green
/// interpolated (bilinear, fractions `fx`, `fy`) from the window rows
/// `r0`, `r1` at its scene point. `k` is `[black, fx, fy, wb, inv, clip]`.
#[inline]
fn dplane_run(dd: &mut [f32], pp: &mut [f32], src: &[u16], r: (&[f32], &[f32]), k: [f32; 6]) {
    #[cfg(target_arch = "x86_64")]
    if wide() {
        // SAFETY: the CPU reports the features the copy is compiled for.
        return unsafe { dplane_run_wide(dd, pp, src, r, k) };
    }
    dplane_run_impl(dd, pp, src, r, k)
}

#[cfg(target_arch = "x86_64")]
#[target_feature(enable = "avx512f,avx512vl,avx2")]
unsafe fn dplane_run_wide(
    dd: &mut [f32],
    pp: &mut [f32],
    src: &[u16],
    r: (&[f32], &[f32]),
    k: [f32; 6],
) {
    dplane_run_impl(dd, pp, src, r, k)
}

#[inline(always)]
fn dplane_run_impl(
    dd: &mut [f32],
    pp: &mut [f32],
    src: &[u16],
    (r0, r1): (&[f32], &[f32]),
    [black, fx, fy2, wbc, inv, clip]: [f32; 6],
) {
    for (((dv, pv), &raw), (a, b)) in dd
        .iter_mut()
        .zip(pp.iter_mut())
        .zip(src)
        .zip(r0.as_chunks::<2>().0.iter().zip(r1.as_chunks::<2>().0))
    {
        let v = f32::from(raw) - black;
        let top = a[0] * (1.0 - fx) + a[1] * fx;
        let bottom = b[0] * (1.0 - fx) + b[1] * fx;
        let g = top * (1.0 - fy2) + bottom * fy2;
        let plain = wbc * v * inv;
        let ok = v < clip;
        *dv = if ok { plain - g } else { f32::NAN };
        *pv = if ok { plain } else { f32::NAN };
    }
}

/// Whether `l`'s buffer has the one photosite of margin right of and below
/// the active area that the virtual members' offsets write into.
pub fn fits_buffer(l: &Layout) -> bool {
    l.stride > l.ax + l.w && l.buffer_height > l.ay + l.h && l.w >= 64 && l.h >= 64
}

/// A frame with `first`'s geometry, levels and identity and `data` as its
/// samples.
pub fn frame_like(first: &mut strehl_raw::Frame, data: Vec<u16>) -> strehl_raw::Frame {
    let own = std::mem::take(&mut first.data);
    let mut f = first.clone();
    first.data = own;
    f.data = data;
    f
}

/// Rebuild `first` and `members` in place into the virtual group: `first`
/// becomes virtual member 1, and the three returned frames members 2-4
/// (the group's own frames where it has them, copies of `first`'s
/// metadata otherwise). `members` beyond the third are left as read (the
/// caller recycles them). `None` when nothing was placed or the buffer
/// lacks the margin; nothing is changed then.
pub fn assemble_group(
    first: &mut strehl_raw::Frame,
    members: Vec<strehl_raw::Frame>,
    fits: &[MemberFit],
    fields: &[Option<Field>],
    sign: f64,
    noise: &NoiseModel,
    params: &Params,
) -> Result<(Outcome, [strehl_raw::Frame; 3], Vec<strehl_raw::Frame>), Vec<strehl_raw::Frame>> {
    assemble_group_with(first, members, fits, fields, sign, noise, params, None)
}

type Assembled = (Outcome, [strehl_raw::Frame; 3], Vec<strehl_raw::Frame>);

#[allow(clippy::too_many_arguments)]
fn assemble_group_with(
    first: &mut strehl_raw::Frame,
    mut members: Vec<strehl_raw::Frame>,
    fits: &[MemberFit],
    fields: &[Option<Field>],
    sign: f64,
    noise: &NoiseModel,
    params: &Params,
    plan: Option<&RowPlan>,
) -> Result<Assembled, Vec<strehl_raw::Frame>> {
    let l = Layout::of(first);
    let placed_members = placements(fits, fields, first, &members, sign);
    if !fits_buffer(&l) || !placed_members.iter().any(Option::is_some) {
        return Err(members);
    }
    let mut placed = vec![None];
    placed.extend(placed_members);
    let n = members.len() + 1;
    // Extra targets for a group of fewer than four members.
    let missing = 4usize.saturating_sub(n);
    let mut extra: Vec<Vec<u16>> = (0..missing).map(|_| first.data.clone()).collect();
    let outcome = {
        let mut bufs: Vec<&mut [u16]> = Vec::with_capacity(n + missing);
        bufs.push(&mut first.data[..]);
        for m in &mut members {
            bufs.push(&mut m.data[..]);
        }
        for e in &mut extra {
            bufs.push(&mut e[..]);
        }
        let targets = std::array::from_fn(|j| if j < n { j } else { n + (j - n) });
        assemble(&mut bufs, n, targets, &l, &placed, noise, params, plan)
    };
    let mut rest: Vec<strehl_raw::Frame> = if members.len() > 3 {
        members.split_off(3)
    } else {
        Vec::new()
    };
    let mut extra = extra.into_iter();
    while members.len() < 3 {
        let data = extra.next().expect("one extra target per missing member");
        members.push(frame_like(first, data));
    }
    let three: [strehl_raw::Frame; 3] = match members.try_into() {
        Ok(t) => t,
        Err(v) => {
            rest.extend(v);
            return Err(rest);
        }
    };
    Ok((outcome, three, rest))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::pixel_shift_cmd::tests::synthetic_noise;
    use strehl_core::pixel_shift::{
        CLIP_FRACTION, MemberView, compensate_rows, covers_all_parities,
    };

    const BLACK: f32 = 512.0;
    const WHITE: f32 = 15360.0;
    const WB: [f32; 4] = [2.0, 1.0, 1.5, f32::NAN];
    const AW: usize = 192;
    const AH: usize = 160;
    const OX: usize = 8;
    const OY: usize = 6;

    /// SplitMix64, the same on every platform.
    struct Rng(u64);
    impl Rng {
        fn u(&mut self) -> f64 {
            self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = self.0;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        }
        fn normal(&mut self) -> f64 {
            let u1 = self.u().max(1e-300);
            let u2 = self.u();
            (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
        }
    }

    /// A band-limited scene as the A7CR rig sees it: random cosines up to
    /// 0.55 cycles per photosite, attenuated by a Gaussian blur of
    /// 0.72 photosites (1.7 px full width at half maximum), shared by the
    /// three colours at different gains, plus a slow colour term.
    struct Scene {
        waves: Vec<(f64, f64, f64, f64)>,
        chroma: Vec<(f64, f64, f64, [f64; 3])>,
        flat: bool,
        /// A rectangle of the scene far above the white level.
        bright: Option<[f64; 4]>,
    }

    impl Scene {
        fn new(seed: u64, contrast: f64) -> Self {
            let mut r = Rng(seed);
            let blur = 0.72f64;
            let waves = (0..96)
                .map(|_| {
                    let f = 0.55 * r.u().sqrt();
                    let a = std::f64::consts::TAU * r.u();
                    let (fx, fy) = (f * a.cos(), f * a.sin());
                    let mtf = (-2.0 * std::f64::consts::PI.powi(2) * blur * blur * f * f).exp();
                    // About 330 DN standard deviation in green at contrast
                    // 1: five sigmas from the mean stay inside the raw
                    // range, so no member clips at 0.
                    (
                        fx,
                        fy,
                        contrast * 120.0 * mtf,
                        std::f64::consts::TAU * r.u(),
                    )
                })
                .collect();
            let chroma = (0..6)
                .map(|_| {
                    let f = 0.04 * r.u();
                    let a = std::f64::consts::TAU * r.u();
                    (
                        f * a.cos(),
                        f * a.sin(),
                        std::f64::consts::TAU * r.u(),
                        [r.u() - 0.5, 0.0, r.u() - 0.5],
                    )
                })
                .collect();
            Self {
                waves,
                chroma,
                flat: false,
                bright: None,
            }
        }

        fn flat() -> Self {
            Self {
                waves: Vec::new(),
                chroma: Vec::new(),
                flat: true,
                bright: None,
            }
        }

        /// Black-subtracted raw value of colour `c` at scene point `(x, y)`
        /// of the reference's active coordinates.
        fn at(&self, c: usize, x: f64, y: f64) -> f64 {
            if let Some(r) = self.bright
                && x >= r[0]
                && x < r[0] + r[2]
                && y >= r[1]
                && y < r[1] + r[3]
            {
                return 30000.0;
            }
            let gain = [0.5, 1.0, 0.65][c];
            if self.flat {
                return gain * 1500.0;
            }
            let mut v = 1500.0;
            for &(fx, fy, a, p) in &self.waves {
                v += a * (std::f64::consts::TAU * (fx * x + fy * y) + p).cos();
            }
            let mut chroma = 0.0;
            for &(fx, fy, p, k) in &self.chroma {
                chroma += 150.0 * k[c] * (std::f64::consts::TAU * (fx * x + fy * y) + p).cos();
            }
            gain * v + chroma
        }
    }

    /// One member: photosite `q` sees `scene(q - shift)` (displaced by a
    /// further `moved.1` inside the rectangle `moved.0`), times `gain`, with
    /// the injected model's noise when `seed` is not zero.
    fn member(
        scene: &Scene,
        shift: [f64; 2],
        gain: f64,
        seed: u64,
        moved: Option<([usize; 4], [f64; 2])>,
    ) -> strehl_raw::Frame {
        member_sized(scene, shift, gain, seed, moved, (AW, AH))
    }

    /// [`member`] with an active area of `aw x ah`.
    fn member_sized(
        scene: &Scene,
        shift: [f64; 2],
        gain: f64,
        seed: u64,
        moved: Option<([usize; 4], [f64; 2])>,
        (aw, ah): (usize, usize),
    ) -> strehl_raw::Frame {
        let (stride, bh) = (aw + 2 * OX, ah + 2 * OY);
        let model = synthetic_noise();
        let mut rng = Rng(seed);
        let mut data = vec![0u16; stride * bh];
        for by in 0..bh {
            for bx in 0..stride {
                let (x, y) = (bx as isize - OX as isize, by as isize - OY as isize);
                let c = cfa_colour(x, y);
                let (mut sx, mut sy) = (x as f64 - shift[0], y as f64 - shift[1]);
                if let Some((r, d)) = moved
                    && x >= r[0] as isize
                    && x < (r[0] + r[2]) as isize
                    && y >= r[1] as isize
                    && y < (r[1] + r[3]) as isize
                {
                    sx -= d[0];
                    sy -= d[1];
                }
                let s = gain * scene.at(c, sx, sy);
                let plane = CfaPlane::rggb_at(x.rem_euclid(2) as usize, y.rem_euclid(2) as usize);
                let n = if seed != 0 {
                    rng.normal() * f64::from(model.sigma(plane, s as f32))
                } else {
                    0.0
                };
                data[by * stride + bx] =
                    (f64::from(BLACK) + s + n).round().clamp(0.0, 65535.0) as u16;
            }
        }
        strehl_raw::Frame {
            data,
            stride,
            buffer_height: bh,
            active: strehl_raw::Region {
                x: OX,
                y: OY,
                width: aw,
                height: ah,
            },
            levels: strehl_core::noise::Levels {
                black: BLACK,
                white: WHITE,
            },
            iso: Some(100.0),
            wb_coeffs: WB,
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "synthetic".into(),
            path: std::path::PathBuf::from(format!("n11-synthetic-{seed}")),
        }
    }

    /// The true colours at the reference's sites, black-subtracted raw.
    fn truth(scene: &Scene) -> [Vec<f32>; 3] {
        std::array::from_fn(|c| {
            let mut v = vec![0f32; AW * AH];
            for y in 0..AH {
                for x in 0..AW {
                    v[y * AW + x] = scene.at(c, x as f64, y as f64) as f32;
                }
            }
            v
        })
    }

    fn mview(f: &strehl_raw::Frame) -> MemberView<'_> {
        MemberView {
            data: &f.data,
            stride: f.stride,
            buffer_height: f.buffer_height,
            active: [f.active.x, f.active.y, f.active.width, f.active.height],
            black: f.levels.black,
            white: f.levels.white,
        }
    }

    /// What the default assembly reads from a virtual group: its R, G, B.
    fn read_virtual(first: &strehl_raw::Frame, three: &[strehl_raw::Frame; 3]) -> [Vec<f32>; 3] {
        let m = [
            mview(first),
            mview(&three[0]),
            mview(&three[1]),
            mview(&three[2]),
        ];
        strehl_core::pixel_shift::assemble(&m, &OUTPUT_OFFSETS, &[1.0; 4], [1.0; 3])
    }

    /// The default's assembly of a covering four-shot group, residuals
    /// compensated as `measured_rows` does.
    fn default_assembly(
        frames: &[strehl_raw::Frame; 4],
        offsets: [(isize, isize); 4],
        residuals: [[f64; 2]; 4],
    ) -> [Vec<f32>; 3] {
        let m = [
            mview(&frames[0]),
            mview(&frames[1]),
            mview(&frames[2]),
            mview(&frames[3]),
        ];
        assert!(covers_all_parities(&offsets));
        let raw = strehl_core::pixel_shift::assemble(&m, &offsets, &[1.0; 4], [1.0; 3]);
        let (w, h) = (AW, AH);
        let trip: Vec<[f32; 3]> = (0..w * h)
            .map(|i| [raw[0][i], raw[1][i], raw[2][i]])
            .collect();
        let mut out = [vec![0f32; w * h], vec![0f32; w * h], vec![0f32; w * h]];
        for y in 1..h - 1 {
            let rows: Vec<[f32; 3]> = trip[(y - 1) * w..(y + 2) * w].to_vec();
            let mut r = vec![0f32; w];
            let mut g = vec![0f32; w];
            let mut b = vec![0f32; w];
            compensate_rows(
                &rows,
                w,
                1,
                y as isize,
                &offsets,
                &residuals,
                1.0,
                [&mut r, &mut g, &mut b],
            );
            out[0][y * w..(y + 1) * w].copy_from_slice(&r);
            out[1][y * w..(y + 1) * w].copy_from_slice(&g);
            out[2][y * w..(y + 1) * w].copy_from_slice(&b);
        }
        out
    }

    /// Member 1 demosaiced (Malvar), black-subtracted raw: what a demoted
    /// group folds.
    fn member1(first: &strehl_raw::Frame) -> [Vec<f32>; 3] {
        use strehl_core::demosaic::{MosaicRows, demosaic_malvar_rows_planar};
        let (w, h) = (AW, AH);
        let mut mosaic = vec![0f32; w * h];
        for y in 0..h {
            for x in 0..w {
                mosaic[y * w + x] = f32::from(first.data[(OY + y) * first.stride + OX + x]) - BLACK;
            }
        }
        let m = MosaicRows {
            data: &mosaic,
            width: w,
            height: h,
            first: 0,
        };
        let mut out = [vec![0f32; w * h], vec![0f32; w * h], vec![0f32; w * h]];
        let [r, g, b] = &mut out;
        for y in 0..h {
            demosaic_malvar_rows_planar(
                &m,
                y,
                &mut r[y * w..(y + 1) * w],
                &mut g[y * w..(y + 1) * w],
                &mut b[y * w..(y + 1) * w],
            );
        }
        out
    }

    /// Mean square error per colour over sites at least `inset` from the
    /// edge (and inside `only`).
    fn mse(
        got: &[Vec<f32>; 3],
        want: &[Vec<f32>; 3],
        inset: usize,
        only: Option<[usize; 4]>,
    ) -> [f64; 3] {
        std::array::from_fn(|c| {
            let (mut s, mut n) = (0f64, 0usize);
            for y in inset..AH - inset {
                for x in inset..AW - inset {
                    if let Some(r) = only
                        && !(x >= r[0] && x < r[0] + r[2] && y >= r[1] && y < r[1] + r[3])
                    {
                        continue;
                    }
                    let d = f64::from(got[c][y * AW + x]) - f64::from(want[c][y * AW + x]);
                    s += d * d;
                    n += 1;
                }
            }
            s / n as f64
        })
    }

    fn fits_for(shifts: &[[f64; 2]]) -> Vec<MemberFit> {
        shifts
            .iter()
            .map(|s| {
                let o = (s[0].round() as isize, s[1].round() as isize);
                MemberFit {
                    offset: o,
                    residual: [s[0] - o.0 as f64, s[1] - o.1 as f64],
                    structure: 1.0,
                    gain: 1.0,
                }
            })
            .collect()
    }

    /// Run the assembly on a group whose members sit at `shifts` (member 1
    /// at zero), placing them at `placed_at` (the measurement), and read
    /// back the rebuilt colours.
    #[allow(clippy::type_complexity)]
    fn run(
        frames: &[strehl_raw::Frame],
        placed_at: &[[f64; 2]],
        params: &Params,
    ) -> ([Vec<f32>; 3], Outcome) {
        run_fields(frames, placed_at, &[], params)
    }

    /// [`run`] with each member's field.
    #[allow(clippy::type_complexity)]
    fn run_fields(
        frames: &[strehl_raw::Frame],
        placed_at: &[[f64; 2]],
        fields: &[Option<Field>],
        params: &Params,
    ) -> ([Vec<f32>; 3], Outcome) {
        let mut first = frames[0].clone();
        let members: Vec<strehl_raw::Frame> = frames[1..].to_vec();
        let fits = fits_for(placed_at);
        let (o, three, _rest) = assemble_group(
            &mut first,
            members,
            &fits,
            fields,
            1.0,
            &synthetic_noise(),
            params,
        )
        .unwrap_or_else(|_| panic!("nothing placed"));
        (read_virtual(&first, &three), o)
    }

    /// A member whose placement varies over the frame: photosite `q` sees
    /// `scene(q - shift - field(q))`.
    fn member_field(scene: &Scene, shift: [f64; 2], field: Field, seed: u64) -> strehl_raw::Frame {
        let mut f = member(scene, shift, 1.0, 0, None);
        let model = synthetic_noise();
        let mut rng = Rng(seed);
        for by in 0..f.buffer_height {
            for bx in 0..f.stride {
                let (x, y) = (bx as isize - OX as isize, by as isize - OY as isize);
                let d = field.at(x as f64, y as f64);
                let c = cfa_colour(x, y);
                let s = scene.at(c, x as f64 - shift[0] - d[0], y as f64 - shift[1] - d[1]);
                let plane = CfaPlane::rggb_at(x.rem_euclid(2) as usize, y.rem_euclid(2) as usize);
                let n = rng.normal() * f64::from(model.sigma(plane, s as f32));
                f.data[by * f.stride + bx] =
                    (f64::from(BLACK) + s + n).round().clamp(0.0, 65535.0) as u16;
            }
        }
        f
    }

    /// A member that rotated and scaled against the reference (a field of
    /// up to 0.4 px over the frame): placed by its field it is rebuilt
    /// better than by its whole-frame shift alone.
    #[test]
    fn a_member_placed_by_its_field_beats_its_whole_frame_shift() {
        let scene = Scene::new(43, 1.0);
        let field = Field {
            centre: [AW as f64 / 2.0, AH as f64 / 2.0],
            a: [[0.002, -0.0025], [0.0025, 0.002]],
            offset: [0.0, 0.0],
            rows: None,
        };
        let mut frames = group(&scene, &CLEAN, 1001);
        frames[2] = member_field(&scene, CLEAN[1], field, 1003);
        let want = truth(&scene);
        let (with, o) = run_fields(&frames, &CLEAN, &[None, Some(field), None], &PARAMS);
        let (without, _) = run(&frames, &CLEAN, &PARAMS);
        let unweighted = Params {
            robust: false,
            ..PARAMS
        };
        let (blind, _) = run(&frames, &CLEAN, &unweighted);
        let (e, e0, eb) = (
            mse(&with, &want, 6, None),
            mse(&without, &want, 6, None),
            mse(&blind, &want, 6, None),
        );
        eprintln!(
            "field: placed by field {e:?}, by shift {e0:?} (unweighted {eb:?}); field {:?}",
            o.field_px
        );
        // The plant is about 50 times steeper than the rig's fields (0.4 px
        // across 96 px against 0.1-0.6 px across 4,750), so the field taken
        // as constant over a 128 px block gives up part of the gain here.
        assert!(
            total(e) < 0.9 * total(e0) && total(e) < 0.9 * total(eb),
            "{e:?} vs {e0:?} / {eb:?}"
        );
        assert!((o.field_px[2] - 0.4).abs() < 0.1, "{:?}", o.field_px);
    }

    /// The affine fit reads back a planted field from tile measurements.
    #[test]
    fn the_affine_fit_reads_back_a_planted_field() {
        let truth = Field {
            centre: [0.0, 0.0],
            a: [[3e-5, -1e-5], [2e-5, 4e-5]],
            offset: [0.05, -0.02],
            rows: None,
        };
        let mut pts = Vec::new();
        for y in [-2000.0, 0.0, 2000.0] {
            for x in [-3500.0, -1200.0, 1200.0, 3500.0] {
                pts.push(([x, y], truth.at(x, y)));
            }
        }
        let f = fit_affine(&pts).unwrap();
        for (a, b) in f.a.iter().flatten().zip(truth.a.iter().flatten()) {
            assert!((a - b).abs() < 1e-9, "{f:?}");
        }
        assert!((f.offset[0] - 0.05).abs() < 1e-9 && (f.offset[1] + 0.02).abs() < 1e-9);
    }

    fn group(scene: &Scene, shifts: &[[f64; 2]], seed: u64) -> Vec<strehl_raw::Frame> {
        let mut v = vec![member(scene, [0.0, 0.0], 1.0, seed, None)];
        for (k, s) in shifts.iter().enumerate() {
            v.push(member(
                scene,
                *s,
                1.0,
                if seed == 0 { 0 } else { seed + 1 + k as u64 },
                None,
            ));
        }
        v
    }

    const CLEAN: [[f64; 2]; 3] = [[1.0, 0.0], [1.0, 1.0], [0.0, 1.0]];
    const SWAY: [[f64; 2]; 3] = [[1.12, -0.02], [1.32, 0.89], [-0.31, 0.81]];

    fn plus(a: [[f64; 2]; 3], d: [[f64; 2]; 3]) -> [[f64; 2]; 3] {
        std::array::from_fn(|k| [a[k][0] + d[k][0], a[k][1] + d[k][1]])
    }

    fn total(e: [f64; 3]) -> f64 {
        e.iter().sum()
    }

    #[test]
    fn the_switch_parses_and_defaults_to_refused() {
        assert_eq!(Mode::parse(None).unwrap(), Mode::Refused);
        for v in ["", " ", "refused", " refused "] {
            assert_eq!(Mode::parse(Some(v)).unwrap(), Mode::Refused, "{v:?}");
        }
        assert_eq!(Mode::parse(Some("gated")).unwrap(), Mode::Gated);
        assert_eq!(Mode::parse(Some(" gated ")).unwrap(), Mode::Gated);
        assert_eq!(Mode::parse(Some("measured")).unwrap(), Mode::Measured);
        assert_eq!(Mode::parse(Some("negate")).unwrap(), Mode::Negate);
        assert_eq!(
            Mode::parse(Some("measured-unscaled")).unwrap(),
            Mode::Unscaled
        );
        assert!(Mode::Unscaled.takes_passing() && Mode::Unscaled.sign() == 1.0);
        for bad in ["on", "Measured", "1", "off", "measured,refused"] {
            let e = Mode::parse(Some(bad)).unwrap_err().to_string();
            assert!(e.contains(ENV), "{bad}: {e}");
        }
        assert!(!Mode::Gated.active() && Mode::Refused.active());
        assert!(Mode::Measured.takes_passing() && !Mode::Refused.takes_passing());
        assert_eq!(Mode::Negate.sign(), -1.0);
    }

    /// Noise-free, still, exact integer offsets: the rebuilt colours are
    /// the truth to within rounding, as the default's are.
    #[test]
    fn a_clean_noise_free_group_comes_back_as_the_truth() {
        let scene = Scene::new(7, 1.0);
        let frames = group(&scene, &CLEAN, 0);
        let (got, o) = run(&frames, &CLEAN, &PARAMS);
        let want = truth(&scene);
        let e = mse(&got, &want, 6, None);
        eprintln!("clean noise-free: mse {e:?}; {o:?}");
        for c in 0..3 {
            let mut worst = Vec::new();
            for y in 6..AH - 6 {
                for x in 6..AW - 6 {
                    let d = (got[c][y * AW + x] - want[c][y * AW + x]).abs();
                    worst.push((d, x, y));
                }
            }
            worst.sort_by(|a, b| b.0.total_cmp(&a.0));
            eprintln!("colour {c} worst: {:?}", &worst[..8]);
        }
        assert!(e.iter().all(|v| *v < 0.5), "{e:?}");
        // Green is two exact samples a site: half a sample's variance.
        assert!((o.green_factor - 0.5).abs() < 0.05, "{o:?}");
        assert!((o.variance_scale() - 1.0).abs() < 0.1);
        assert_eq!(o.clipped, 0);
    }

    /// The failing input for a placement-blind assembly, and the default's
    /// first-order compensation, on known truth: members that swayed by
    /// 0.1-0.3 px, noise-free. Measured placement must beat both reading the
    /// integer offsets and the default.
    #[test]
    fn a_swayed_group_is_rebuilt_where_it_was_measured() {
        let scene = Scene::new(11, 1.0);
        let frames = group(&scene, &SWAY, 0);
        let want = truth(&scene);
        let (got, _) = run(&frames, &SWAY, &PARAMS);
        let integer: Vec<[f64; 2]> = SWAY.iter().map(|s| [s[0].round(), s[1].round()]).collect();
        let (blind, _) = run(&frames, &integer, &PARAMS);
        let fits = fits_for(&SWAY);
        let mut offsets = [(0isize, 0isize); 4];
        let mut residuals = [[0f64; 2]; 4];
        for k in 0..3 {
            offsets[k + 1] = fits[k].offset;
            residuals[k + 1] = fits[k].residual;
        }
        let four: [strehl_raw::Frame; 4] = frames.clone().try_into().unwrap();
        let default = default_assembly(&four, offsets, residuals);
        let (e, eb, ed) = (
            mse(&got, &want, 6, None),
            mse(&blind, &want, 6, None),
            mse(&default, &want, 6, None),
        );
        eprintln!("sway: measured {e:?}, integer {eb:?}, default {ed:?}");
        assert!(total(e) < 0.5 * total(eb), "{e:?} vs integer {eb:?}");
        assert!(total(e) < total(ed), "{e:?} vs default {ed:?}");
    }

    /// A member that slipped a whole photosite onto another member's parity
    /// (the gate demotes the group): the default folds member 1 alone. Here
    /// the slipped member is placed where it landed and the missing parity's
    /// red and blue are filled from the neighbours; with noise, the error is
    /// far under member 1's.
    #[test]
    fn a_slipped_member_is_placed_where_it_landed() {
        let scene = Scene::new(13, 1.0);
        // Member 3 meant (1, 1), landed (1, 0) + residual: two members at
        // the same parity, none at (1, 1).
        let slipped: [[f64; 2]; 3] = [[1.08, 0.05], [0.93, -0.1], [0.04, 1.06]];
        let offs: Vec<(isize, isize)> = std::iter::once((0, 0))
            .chain(
                slipped
                    .iter()
                    .map(|s| (s[0].round() as isize, s[1].round() as isize)),
            )
            .collect();
        assert!(
            !covers_all_parities(&offs),
            "the plant must fail the default's parity test"
        );
        let frames = group(&scene, &slipped, 101);
        let want = truth(&scene);
        let (got, o) = run(&frames, &slipped, &PARAMS);
        let one = member1(&frames[0]);
        let (e, e1) = (mse(&got, &want, 6, None), mse(&one, &want, 6, None));
        eprintln!("slipped: measured {e:?}, member 1 {e1:?}; {o:?}");
        for c in 0..3 {
            assert!(e[c] < 0.6 * e1[c], "colour {c}: {e:?} vs member 1 {e1:?}");
        }
        assert_eq!(o.placed, 4);
    }

    /// A group with a member missing (three files): rebuilt from three, the
    /// green noise rises over a complete group's and the variance scale says
    /// so; still well under member 1 alone.
    #[test]
    fn a_missing_member_is_three_members() {
        let scene = Scene::new(17, 1.0);
        let three = [[1.03, 0.02], [0.05, 0.97]];
        let frames = group(&scene, &three, 201);
        let want = truth(&scene);
        let (got, o) = run(&frames, &three, &PARAMS);
        let one = member1(&frames[0]);
        let (e, e1) = (mse(&got, &want, 6, None), mse(&one, &want, 6, None));
        eprintln!("missing member: measured {e:?}, member 1 {e1:?}; {o:?}");
        assert!(total(e) < 0.7 * total(e1), "{e:?} vs member 1 {e1:?}");
        assert!(
            o.green_factor > 0.55,
            "three members carry more noise: {o:?}"
        );
        assert!(o.variance_scale() > 1.05);
    }

    /// Sixteen members on the half-photosite lattice, jittered: the green
    /// noise is a fraction of a four-shot group's, and the error on a
    /// detailed scene under a four-shot group's of the same members.
    #[test]
    fn a_sixteen_shot_group_is_the_same_problem() {
        let scene = Scene::new(19, 1.0);
        let mut rng = Rng(5);
        let mut shifts = Vec::new();
        for (a, b) in [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)] {
            for (c, d) in [(0.0, 0.0), (0.5, 0.0), (0.5, 0.5), (0.0, 0.5)] {
                shifts.push([a + c + 0.1 * (rng.u() - 0.5), b + d + 0.1 * (rng.u() - 0.5)]);
            }
        }
        let shifts = &shifts[1..];
        let frames = group(&scene, shifts, 301);
        let want = truth(&scene);
        let (got, o) = run(&frames, shifts, &PARAMS);
        // The four-shot subset: members at whole-photosite positions.
        let idx = [0usize, 4, 8, 12];
        let four: Vec<strehl_raw::Frame> = idx.iter().map(|&i| frames[i].clone()).collect();
        let four_at: Vec<[f64; 2]> = idx[1..].iter().map(|&i| shifts[i - 1]).collect();
        let (got4, o4) = run(&four, &four_at, &PARAMS);
        let (e, e4) = (mse(&got, &want, 6, None), mse(&got4, &want, 6, None));
        eprintln!(
            "sixteen: {e:?} ({:.3}), four of them: {e4:?} ({:.3})",
            o.green_factor, o4.green_factor
        );
        assert!(o.green_factor < 0.5 * o4.green_factor, "{o:?} vs {o4:?}");
        assert!(total(e) < total(e4), "{e:?} vs {e4:?}");
        assert_eq!(o.placed, 16);
    }

    /// The placebos: the residuals reversed, and the members' placements
    /// shuffled among them. Both must score worse than the measurement on
    /// the same swayed, noisy group.
    #[test]
    fn misplaced_members_score_worse() {
        let scene = Scene::new(23, 1.0);
        let frames = group(&scene, &SWAY, 401);
        let want = truth(&scene);
        let (got, _) = run(&frames, &SWAY, &PARAMS);
        let fits = fits_for(&SWAY);
        let negated: Vec<[f64; 2]> = fits
            .iter()
            .map(|f| {
                [
                    f.offset.0 as f64 - f.residual[0],
                    f.offset.1 as f64 - f.residual[1],
                ]
            })
            .collect();
        let (neg, _) = run(&frames, &negated, &PARAMS);
        let shuffled = [SWAY[1], SWAY[2], SWAY[0]];
        let (shuf, os) = run(&frames, &shuffled, &PARAMS);
        let (e, en, es) = (
            mse(&got, &want, 6, None),
            mse(&neg, &want, 6, None),
            mse(&shuf, &want, 6, None),
        );
        eprintln!(
            "placebo: measured {e:?}, negated {en:?}, shuffled {es:?} (weights {:?})",
            os.mean_weight
        );
        assert!(total(en) > 1.3 * total(e), "{e:?} vs negated {en:?}");
        assert!(total(es) > 1.3 * total(e), "{e:?} vs shuffled {es:?}");
        // The robustness weight sees the shuffled members as wrong (most of
        // them a photosite off: refused nearly everywhere there is detail).
        let (_, om) = run(&frames, &SWAY, &PARAMS);
        let mean = |o: &Outcome| o.mean_weight[1..].iter().sum::<f32>() / 3.0;
        assert!(mean(&os) < 0.5 * mean(&om), "{os:?} vs {om:?}");
    }

    /// The failing input for an unweighted regression: one member displaced
    /// 3 photosites over a patch (local motion). Unweighted it ghosts; the
    /// robustness weight refuses the member there and keeps the error near
    /// a group without it.
    #[test]
    fn the_fast_round_is_the_reference_round() {
        let top = f32::from(CONTAINER_MAX_DN - 3);
        let special = [
            f32::NAN,
            f32::INFINITY,
            f32::NEG_INFINITY,
            0.0,
            -0.0,
            0.5,
            -0.5,
            1.5,
            2.5,
            -1.0,
            -1.5,
            top,
            top + 0.5,
            top + 1.0,
            top + 1.5,
            2.0 * top + 0.5,
            2.0 * top + 1.0,
            f32::MAX,
            f32::MIN,
            f32::MIN_POSITIVE,
            0.499_999_97,
            65_535.5,
            2.147_483_6e9,
            -2.147_483_6e9,
        ];
        let sweep = (0..u32::MAX / 997).map(|k| f32::from_bits(k * 997));
        let near = (-200_000i32..200_000).map(|k| k as f32 * 0.25);
        for x in special.into_iter().chain(sweep).chain(near) {
            for t in [top, 2.0 * top] {
                assert_eq!(
                    round_clamp_fast(x, t).to_bits(),
                    round_clamp_ref(x, t).to_bits(),
                    "{x:e} top {t}"
                );
            }
        }
    }

    #[test]
    fn a_partial_assembly_writes_the_whole_ones_values_where_it_says() {
        // A swayed group with a member that moved in places (weights under 1
        // near the patch, so the check's restriction matters) and a field.
        let scene = Scene::new(61, 1.2);
        let patch = [40usize, 120, 60, 30];
        let mut frames = group(&scene, &SWAY, 611);
        frames[3] = member(&scene, SWAY[2], 1.0, 613, Some((patch, [2.5, 0.5])));
        let field = Field {
            centre: [AW as f64 / 2.0, AH as f64 / 2.0],
            a: [[0.001, -0.002], [0.002, 0.001]],
            offset: [0.0, 0.0],
            rows: None,
        };
        let fields = [None, Some(field), None];
        let fits = fits_for(&SWAY);
        let noise = synthetic_noise();
        let mut whole = frames[0].clone();
        let (_, whole3, _) = assemble_group(
            &mut whole,
            frames[1..].to_vec(),
            &fits,
            &fields,
            1.0,
            &noise,
            &PARAMS,
        )
        .unwrap_or_else(|_| panic!("nothing placed"));
        let bh = frames[0].buffer_height;
        let mut partial_rows_seen = 0;
        for (lo, hi) in [
            (OY + 150, OY + 156),
            (OY + 140, OY + 142),
            (OY + 2, OY + 5),
            (OY + 127, OY + 129),
            (0, bh),
        ] {
            let want: Vec<bool> = (0..bh).map(|b| b >= lo && b < hi).collect();
            let (plan, input) = row_plan(&frames[0], &fits, &fields, 1.0, &want);
            // Every row the plan does not read is garbage, as after a
            // row-range decode.
            let mut inputs: Vec<strehl_raw::Frame> = frames.clone();
            for f in &mut inputs {
                for (b, keep) in input.iter().enumerate() {
                    if !keep {
                        f.data[b * f.stride..(b + 1) * f.stride].fill(65535);
                    }
                }
            }
            let mut first = inputs.remove(0);
            let (three, valid) = assemble_group_rows(
                &mut first, inputs, &fits, &fields, 1.0, &noise, &PARAMS, &plan, &input,
            )
            .unwrap_or_else(|_| panic!("refused"));
            for b in lo..hi {
                assert!(
                    valid[b] || b < OY || b > OY + AH,
                    "row {b} of {lo}..{hi} not exact"
                );
            }
            for (b, ok) in valid.iter().enumerate() {
                if !ok {
                    continue;
                }
                let row = b * first.stride..(b + 1) * first.stride;
                assert_eq!(first.data[row.clone()], whole.data[row.clone()], "row {b}");
                for (m, w) in three.iter().zip(&whole3) {
                    assert_eq!(m.data[row.clone()], w.data[row.clone()], "row {b}");
                }
            }
            if plan.input.iter().any(|v| !v) && plan.strips.iter().any(|v| !v) {
                partial_rows_seen += 1;
            }
        }
        // The narrow windows left active rows unread and strips unrun (the
        // test exercised a partial plan, not only a whole one).
        assert!(partial_rows_seen >= 2, "{partial_rows_seen}");
    }

    #[test]
    fn a_member_that_moved_in_places_is_refused_there() {
        let scene = Scene::new(29, 1.4);
        let patch = [64usize, 48, 80, 64];
        let mut frames = group(&scene, &CLEAN, 501);
        frames[2] = member(&scene, CLEAN[1], 1.0, 503, Some((patch, [3.0, 0.0])));
        let want = truth(&scene);
        let unweighted = Params {
            robust: false,
            ..PARAMS
        };
        let (plain, _) = run(&frames, &CLEAN, &unweighted);
        let (got, o) = run(&frames, &CLEAN, &PARAMS);
        // The same group without the moved member, for reference.
        let without: Vec<strehl_raw::Frame> =
            [0usize, 1, 3].iter().map(|&i| frames[i].clone()).collect();
        let (three, _) = run(&without, &[CLEAN[0], CLEAN[2]], &PARAMS);
        let inner = [patch[0] + 8, patch[1] + 8, patch[2] - 16, patch[3] - 16];
        let (ep, eg, e3) = (
            mse(&plain, &want, 6, Some(inner)),
            mse(&got, &want, 6, Some(inner)),
            mse(&three, &want, 6, Some(inner)),
        );
        eprintln!(
            "moved patch: unweighted {ep:?}, weighted {eg:?}, without the member {e3:?}; {:?}",
            o.mean_weight
        );
        assert!(
            total(ep) > 4.0 * total(e3),
            "the input must make an unweighted regression fail"
        );
        assert!(total(eg) < 1.5 * total(e3), "{eg:?} vs {e3:?}");
        assert!(
            o.refused_tiles[2] > 0.0 && o.refused_tiles[1] == 0.0,
            "{o:?}"
        );
    }

    /// The noise the plane carries: on a flat field, the measured variance
    /// of the rebuilt green against the truth matches `green_factor` times
    /// the model's (the scale handed to the fold), for a clean group and
    /// for three members.
    #[test]
    fn the_variance_scale_is_the_noise_the_plane_carries() {
        let scene = Scene::flat();
        let model = synthetic_noise();
        for shifts in [&CLEAN[..], &[[1.03, 0.02], [0.05, 0.97]][..], &SWAY[..]] {
            let (mut sum, mut n) = (0f64, 0usize);
            let mut factor = 0.0;
            for seed in 0..4u64 {
                let frames = group(&scene, shifts, 900 + 10 * seed);
                let (got, o) = run(&frames, shifts, &PARAMS);
                factor = o.green_factor;
                for y in 8..AH - 8 {
                    for x in 8..AW - 8 {
                        let d = f64::from(got[1][y * AW + x]) - 1500.0;
                        sum += d * d;
                        n += 1;
                    }
                }
            }
            let measured = sum / n as f64;
            let single = f64::from(model.variance(CfaPlane::G1, 1500.0));
            let ratio = measured / single;
            eprintln!("flat {shifts:?}: measured {ratio:.3} of a sample, predicted {factor:.3}");
            assert!(
                (ratio / factor - 1.0).abs() < 0.12,
                "measured {ratio:.3}, predicted {factor:.3}"
            );
        }
    }

    /// Clipped samples: a site whose stencil leans on one is written at the
    /// white level (so highlight fusion sees it), and nothing outside the
    /// bright region is clipped.
    #[test]
    fn clipped_samples_make_clipped_sites() {
        let mut scene = Scene::new(31, 1.0);
        scene.bright = Some([120.0, 40.0, 20.0, 20.0]);
        let frames = group(&scene, &SWAY, 601);
        let (got, o) = run(&frames, &SWAY, &PARAMS);
        let clip = CLIP_FRACTION * (WHITE - BLACK);
        assert!(o.clipped > 0);
        for y in 0..AH {
            for x in 0..AW {
                let inside = (120..140).contains(&x) && (40..60).contains(&y);
                let far = !(117..143).contains(&x) || !(37..63).contains(&y);
                for (c, plane) in got.iter().enumerate() {
                    let v = plane[y * AW + x];
                    if inside {
                        assert!(v >= clip, "({x}, {y}) colour {c}: {v}");
                    }
                    if far {
                        assert!(v < clip, "({x}, {y}) colour {c}: {v}");
                    }
                }
            }
        }
    }

    /// The failing input of 2026-11-29 (second): where green is pinned and
    /// red and blue are not, each colour keeps its own samples. An earlier
    /// build rebuilt red and blue only through green and wrote the whole site
    /// pinned, turning a coloured glint flat grey where nothing replaced it.
    #[test]
    fn a_pinned_green_leaves_red_and_blue_their_values() {
        let mut frames = group(&Scene::flat(), &SWAY, 0);
        let (r0, r1) = ((90isize, 40isize), (130isize, 80isize));
        let level = 8_000.0f32;
        for f in &mut frames {
            for by in 0..f.buffer_height {
                for bx in 0..f.stride {
                    let (x, y) = (bx as isize - OX as isize, by as isize - OY as isize);
                    if x >= r0.0 && x < r1.0 && y >= r0.1 && y < r1.1 {
                        f.data[by * f.stride + bx] = if cfa_colour(x, y) == 1 {
                            CONTAINER_MAX_DN
                        } else {
                            (BLACK + level) as u16
                        };
                    }
                }
            }
        }
        let (got, _) = run(&frames, &SWAY, &PARAMS);
        let pin = f32::from(CONTAINER_MAX_DN) - BLACK;
        for y in 50..70 {
            for x in 100..120 {
                let i = y * AW + x;
                assert_eq!(got[1][i], pin, "({x}, {y}) green");
                for c in [0, 2] {
                    assert!(
                        (got[c][i] - level).abs() < 2.0,
                        "({x}, {y}) colour {c}: {}",
                        got[c][i]
                    );
                }
            }
        }
    }

    /// The failing input of 2026-11-29: a highlight above 95 % of the
    /// model's range but under the container's pin is data. It must come back
    /// as its value, not as a clipped site (an earlier build wrote such sites
    /// at the white level and turned out-of-focus glints into flat blobs).
    #[test]
    fn a_bright_unpinned_highlight_keeps_its_value() {
        let mut scene = Scene::flat();
        scene.bright = Some([100.0, 50.0, 30.0, 30.0]);
        let mut frames = group(&scene, &SWAY, 0);
        // Within the bright rectangle every colour reads 14,900 DN over black:
        // over CLIP_FRACTION of the range, under the pin.
        let level = 14_900.0f32;
        assert!(level > CLIP_FRACTION * (WHITE - BLACK));
        assert!(level + BLACK < f32::from(CONTAINER_MAX_DN - 2));
        for f in &mut frames {
            for v in &mut f.data {
                if *v >= 20_000 {
                    *v = (BLACK + level) as u16;
                }
            }
        }
        let (got, o) = run(&frames, &SWAY, &PARAMS);
        assert_eq!(o.clipped, 0, "{o:?}");
        for y in 56..74 {
            for x in 106..124 {
                for (c, plane) in got.iter().enumerate() {
                    let v = plane[y * AW + x];
                    assert!((v - level).abs() < 2.0, "({x}, {y}) colour {c}: {v}");
                }
            }
        }
    }

    /// Members that cannot be placed change nothing, and a group with none
    /// placed is refused untouched.
    #[test]
    fn a_group_with_nothing_placed_is_left_alone() {
        let frames = group(&Scene::new(37, 1.0), &CLEAN, 701);
        let mut first = frames[0].clone();
        let mut fits = fits_for(&CLEAN);
        fits[0].structure = 0.5;
        fits[1].residual = [f64::NAN, 0.0];
        fits[2].gain = 0.0;
        let back = assemble_group(
            &mut first,
            frames[1..].to_vec(),
            &fits,
            &[],
            1.0,
            &synthetic_noise(),
            &PARAMS,
        );
        assert!(back.is_err());
        assert!(first.data == frames[0].data);
        // Past the reach: refused too.
        let far = fits_for(&[[3.5, 0.0], [1.0, 1.0], [0.0, 1.0]]);
        let p = placements(&far, &[], &first, &frames[1..], 1.0);
        assert!(p[0].is_none() && p[1].is_some());
    }

    /// The strips' stencil memo is exact: over a 61 MP frame, tiles that
    /// share a key are given bit for bit the stencils their own solve gives,
    /// and most tiles share one (`x + shift` rounds alike across a binade).
    #[test]
    fn tiles_sharing_a_memo_key_share_their_stencils() {
        let src = |shift: [f64; 2], gain: f64| {
            Some(Src {
                shift,
                inv: (1.0 / gain) as f32,
                field: None,
            })
        };
        let srcs = vec![
            src([0.0, 0.0], 1.0),
            src([0.937_1, -2.013_3], 1.02),
            None,
            src([-0.091_9, 1.006_3], 0.98),
        ];
        let same = |a: &[Stencil; 4], b: &[Stencil; 4]| {
            a.iter().zip(b).all(|(a, b)| {
                a.sq.to_bits() == b.sq.to_bits()
                    && a.taps.len() == b.taps.len()
                    && a.taps.iter().zip(&b.taps).all(|(s, t)| {
                        (s.k, s.dx, s.dy, s.c.to_bits(), s.sig)
                            == (t.k, t.dx, t.dy, t.c.to_bits(), t.sig)
                    })
            })
        };
        let (w, h) = (9_504usize, 6_336usize);
        for wts in [[1.0, 0.812_5, 1.0, 0.3], [1.0, 0.0, 1.0, 0.999]] {
            let mut seen: HashMap<Vec<u64>, [Stencil; 4]> = HashMap::new();
            let (mut tiles, mut shared) = (0usize, 0usize);
            for y0 in (0..h).step_by(TILE * 7) {
                for x0 in (0..w).step_by(TILE * 5) {
                    for colour in 0..3 {
                        let c = block_centre(x0, y0, w, h);
                        let st = tile_stencils(&srcs, &wts, colour, x0, y0, c, &PARAMS);
                        let key = memo_key(&local(&srcs, c.0, c.1), &wts, colour, x0, y0);
                        tiles += 1;
                        match seen.get(&key) {
                            Some(prev) => {
                                shared += 1;
                                assert!(same(prev, &st), "tile ({x0}, {y0}) colour {colour}");
                            }
                            None => {
                                seen.insert(key, st);
                            }
                        }
                    }
                }
            }
            assert!(shared * 10 > tiles * 9, "{shared} of {tiles} shared");
        }
    }

    /// A block of tiles each with their own stencils run side by side
    /// ([`Lanes`]) writes the bytes the tiles write one at a time: on a frame
    /// with interior blocks, a swayed group with a field and members that
    /// moved in places (weights under 1 over many tiles, so blocks mix
    /// weights; some at 0, so some tiles lose a member's taps).
    #[test]
    fn tiles_side_by_side_write_what_they_write_one_at_a_time() {
        let size = (512usize, 384usize);
        let scene = Scene::new(73, 1.1);
        let mut frames = vec![member_sized(&scene, [0.0, 0.0], 1.0, 731, None, size)];
        let moved = [
            None,
            Some(([150usize, 60, 70, 90], [2.0, -0.5])),
            Some(([280usize, 170, 120, 40], [-1.5, 2.5])),
        ];
        for (k, (s, m)) in SWAY.iter().zip(moved).enumerate() {
            frames.push(member_sized(&scene, *s, 1.0, 732 + k as u64, m, size));
        }
        let field = Field {
            centre: [size.0 as f64 / 2.0, size.1 as f64 / 2.0],
            a: [[0.0008, -0.0011], [0.0011, 0.0008]],
            offset: [0.0, 0.0],
            rows: None,
        };
        let fields = [None, Some(field), None];
        let fits = fits_for(&SWAY);
        let noise = synthetic_noise();
        let assemble = |params: &Params| {
            let mut first = frames[0].clone();
            let (o, three, _) = assemble_group(
                &mut first,
                frames[1..].to_vec(),
                &fits,
                &fields,
                1.0,
                &noise,
                params,
            )
            .unwrap_or_else(|_| panic!("nothing placed"));
            (first, three, o)
        };
        let before = LANES_BUILT.load(std::sync::atomic::Ordering::Relaxed);
        let (first, three, o) = assemble(&PARAMS);
        assert!(
            LANES_BUILT.load(std::sync::atomic::Ordering::Relaxed) > before,
            "no block ran side by side"
        );
        assert!(
            o.refused_tiles.iter().any(|r| *r > 0.0),
            "the moved patches must refuse tiles: {o:?}"
        );
        let (first1, three1, o1) = assemble(&Params {
            lanes: false,
            ..PARAMS
        });
        assert_eq!(first.data, first1.data);
        for (a, b) in three.iter().zip(&three1) {
            assert_eq!(a.data, b.data);
        }
        assert_eq!(format!("{o:?}"), format!("{o1:?}"));
    }

    /// The kernel widths were chosen on known truth: on a swayed noisy group
    /// the defaults are no worse than the neighbouring choices, and a clean
    /// noise-free group stays exact. (Prints the table for the record.)
    #[test]
    fn the_kernel_widths_were_chosen_on_known_truth() {
        let scene = Scene::new(41, 1.0);
        let frames = group(
            &scene,
            &plus(CLEAN, [[0.21, -0.18], [-0.27, 0.16], [0.12, 0.3]]),
            801,
        );
        let at = plus(CLEAN, [[0.21, -0.18], [-0.27, 0.16], [0.12, 0.3]]);
        let want = truth(&scene);
        let mut best = f64::INFINITY;
        let mut chosen = f64::NAN;
        for sn in [0.2, 0.3, 0.4] {
            for sg in [0.5, 0.7, 1.0] {
                for sc in [0.6, 0.8, 1.1] {
                    let p = Params {
                        sigma_near: sn,
                        sigma_green: sg,
                        sigma_colour: sc,
                        ..PARAMS
                    };
                    let (got, _) = run(&frames, &at, &p);
                    let e = mse(&got, &want, 6, None);
                    eprintln!(
                        "sigma near {sn}, green slope {sg}, colour slope {sc}: {e:.1?} total {:.1}",
                        total(e)
                    );
                    best = best.min(total(e));
                    if p == PARAMS {
                        chosen = total(e);
                    }
                }
            }
        }
        assert!(chosen <= 1.15 * best, "chosen {chosen:.1}, best {best:.1}");
    }
}

/// The band's window of rebuilt green: rows of bands `b - 1 ..= b + 1`.
struct GWin<'a> {
    g: &'a [f32],
    wrow_lo: isize,
    w: usize,
    h: usize,
}

impl GWin<'_> {
    /// Green at `(x, y)`, clamped into the frame and the window.
    #[inline]
    fn at(&self, x: isize, y: isize) -> f32 {
        let (w, h) = (self.w as isize, self.h as isize);
        let yc = y.clamp(0, h - 1).clamp(
            self.wrow_lo.max(0),
            (self.wrow_lo + 3 * TILE as isize - 1).min(h - 1),
        );
        let xc = x.clamp(0, w - 1);
        self.g[((yc - self.wrow_lo) as usize) * self.w + xc as usize]
    }
}

/// Per tile of a colour region: red's and blue's `sum c^2`, sites, clipped.
type ColourStats = (f64, f64, u64, u64);

/// `x.round().clamp(0, top)` (half away from zero; NaN to 0), as the
/// encode first wrote it ([`round_clamp_fast`] is the same value).
#[cfg(test)]
fn round_clamp_ref(x: f32, top: f32) -> f32 {
    // `trunc` through an integer: the same value below 2^31; anything
    // larger clamps to `top` either way.
    let t = (x as i32) as f32;
    let r = if x - t >= 0.5 { t + 1.0 } else { t };
    r.clamp(0.0, top)
}

/// [`round_clamp_ref`] without the saturating conversions, so it vectorizes
/// to plain instructions: the input is first held to `-1..=top + 1` (NaN
/// to -1), where every value rounds and clamps as before (above `top + 1`
/// and at it the result is `top`; below -1 and at it, 0), and that range
/// converts to an integer exactly.
#[inline(always)]
fn round_clamp_fast(x: f32, top: f32) -> f32 {
    let x = x.max(-1.0).min(top + 1.0);
    // SAFETY: `x` is finite and within `-1..=top + 1` (`top` under 2^24).
    let t = unsafe { x.to_int_unchecked::<i32>() } as f32;
    let r = if x - t >= 0.5 { t + 1.0 } else { t };
    r.clamp(0.0, top)
}

/// Whether the per-site loops run in their AVX-512 copies
/// (`strehl_core::align::wide_vectors`, `STREHL_NO_WIDE_VECTORS`): each
/// site's arithmetic is the same operations in the same order whatever the
/// vector width (no lane combines with another, and nothing is fused), so
/// both copies write the same bits.
#[inline]
fn wide() -> bool {
    #[cfg(target_arch = "x86_64")]
    {
        strehl_core::align::wide_vectors()
    }
    #[cfg(not(target_arch = "x86_64"))]
    {
        false
    }
}

/// Red and blue over one region (`rows x cols` from `(x0, y0)`), sharing
/// stencils `rs` and `bs`, encoded with green into the four virtual
/// members' values, and per tile of it, in order, its statistics.
#[allow(clippy::too_many_arguments)]
fn colour_region(
    ctx: &Ctx<'_>,
    dplanes: &[Option<DPlane>],
    gwin: &GWin<'_>,
    rs: &[St<'_>],
    bs: &[St<'_>],
    lanes: Option<(&Lanes, &Lanes)>,
    cx: (usize, usize),
    cy: (usize, usize),
    inner: bool,
) -> ([Vec<u16>; 4], Vec<ColourStats>) {
    #[cfg(target_arch = "x86_64")]
    if wide() {
        // SAFETY: the CPU reports the features the copy is compiled for.
        return unsafe { colour_region_wide(ctx, dplanes, gwin, rs, bs, lanes, cx, cy, inner) };
    }
    colour_region_impl(ctx, dplanes, gwin, rs, bs, lanes, cx, cy, inner)
}

#[cfg(target_arch = "x86_64")]
#[target_feature(enable = "avx512f,avx512vl,avx2")]
#[allow(clippy::too_many_arguments)]
unsafe fn colour_region_wide(
    ctx: &Ctx<'_>,
    dplanes: &[Option<DPlane>],
    gwin: &GWin<'_>,
    rs: &[St<'_>],
    bs: &[St<'_>],
    lanes: Option<(&Lanes, &Lanes)>,
    cx: (usize, usize),
    cy: (usize, usize),
    inner: bool,
) -> ([Vec<u16>; 4], Vec<ColourStats>) {
    colour_region_impl(ctx, dplanes, gwin, rs, bs, lanes, cx, cy, inner)
}

#[inline(always)]
#[allow(clippy::too_many_arguments)]
fn colour_region_impl(
    ctx: &Ctx<'_>,
    dplanes: &[Option<DPlane>],
    gwin: &GWin<'_>,
    rs: &[St<'_>],
    bs: &[St<'_>],
    lanes: Option<(&Lanes, &Lanes)>,
    (x0, cols): (usize, usize),
    (y0, rows): (usize, usize),
    inner: bool,
) -> ([Vec<u16>; 4], Vec<ColourStats>) {
    let l = ctx.l;
    let (w, h) = (l.w, l.h);
    let w2 = ctx.snap.w2;
    let clip_u16 = CONTAINER_MAX_DN;
    let top = f32::from(CONTAINER_MAX_DN - 3);
    // The colour at each site: green plus the colour difference, or where
    // that leans on a pinned green, the colour's own samples by the same
    // stencil (its coefficients sum to one); NaN where it leans on a pinned
    // sample of its own.
    let mut greens = vec![f32::NAN; rows * cols];
    let mut red = vec![f32::NAN; rows * cols];
    let mut blue = vec![f32::NAN; rows * cols];
    let mut acc_d = [0f32; BLOCK / 2];
    let mut acc_p = [0f32; BLOCK / 2];
    let mut nan_d = [false; BLOCK / 2];
    let mut nan_p = [false; BLOCK / 2];
    for yy in 0..rows {
        let y = (y0 + yy) as isize;
        if inner {
            // Inside the frame and the window: no clamp.
            let i = (y - gwin.wrow_lo) as usize * w + x0;
            greens[yy * cols..(yy + 1) * cols].copy_from_slice(&gwin.g[i..i + cols]);
        } else {
            for xx in 0..cols {
                greens[yy * cols + xx] = gwin.at((x0 + xx) as isize, y);
            }
        }
        for px in 0..2 {
            let n = (cols + 1 - px) / 2;
            let p = (yy % 2) * 2 + px;
            if let Some((rl, bl)) = lanes {
                // As below, each site with its own tile's coefficients.
                for (tiles, lp, outv) in [
                    (rs, &rl.parity[p], &mut red),
                    (bs, &bl.parity[p], &mut blue),
                ] {
                    let (acc_d, acc_p) = (&mut acc_d[..n], &mut acc_p[..n]);
                    let (nan_d, nan_p) = (&mut nan_d[..n], &mut nan_p[..n]);
                    for i in 0..n {
                        let g = greens[yy * cols + px + 2 * i];
                        acc_d[i] = g;
                        nan_d[i] = g.is_nan();
                    }
                    acc_p.fill(0.0);
                    nan_p.fill(false);
                    for (j, &(k, dx, dy)) in lp.taps.iter().enumerate() {
                        let Some(dp) = dplanes[k].as_ref() else {
                            continue;
                        };
                        let x = (x0 + px) as isize + dx;
                        let i = (y + dy - dp.qa) as usize * w2 + (x as usize >> 1);
                        let sd = &dp.d[i..i + n];
                        let (cs, sg) = (&lp.c[j * n..(j + 1) * n], &lp.sig[j * n..(j + 1) * n]);
                        for ((((ad, zd), &vd), &c), &s) in acc_d
                            .iter_mut()
                            .zip(nan_d.iter_mut())
                            .zip(sd)
                            .zip(cs)
                            .zip(sg)
                        {
                            let bd = vd.is_nan();
                            *ad += if bd { 0.0 } else { c * vd };
                            *zd |= bd & s;
                        }
                    }
                    for j in 0..n {
                        if !nan_d[j] {
                            continue;
                        }
                        for t in &tiles[(px + 2 * j) / TILE][p].taps {
                            let Some(dp) = dplanes[t.k].as_ref() else {
                                continue;
                            };
                            let x = (x0 + px + 2 * j) as isize + t.dx;
                            let vp = dp.p[(y + t.dy - dp.qa) as usize * w2 + (x as usize >> 1)];
                            if vp.is_nan() {
                                nan_p[j] |= t.sig;
                            } else {
                                acc_p[j] += t.c * vp;
                            }
                        }
                    }
                    for j in 0..n {
                        outv[yy * cols + px + 2 * j] = if lp.empty[j] {
                            f32::NAN
                        } else if !nan_d[j] {
                            acc_d[j]
                        } else if !nan_p[j] {
                            acc_p[j]
                        } else {
                            f32::NAN
                        };
                    }
                }
                continue;
            }
            for (st, outv) in [(&rs[0][p], &mut red), (&bs[0][p], &mut blue)] {
                if st.taps.is_empty() {
                    continue; // NaN
                }
                let (acc_d, acc_p) = (&mut acc_d[..n], &mut acc_p[..n]);
                let (nan_d, nan_p) = (&mut nan_d[..n], &mut nan_p[..n]);
                for i in 0..n {
                    let g = greens[yy * cols + px + 2 * i];
                    acc_d[i] = g;
                    nan_d[i] = g.is_nan();
                }
                acc_p.fill(0.0);
                nan_p.fill(false);
                for t in &st.taps {
                    let Some(dp) = dplanes[t.k].as_ref() else {
                        continue;
                    };
                    let (c, sig) = (t.c, t.sig);
                    if inner {
                        let x = (x0 + px) as isize + t.dx;
                        let i = (y + t.dy - dp.qa) as usize * w2 + (x as usize >> 1);
                        // The plain colours only where the difference fails,
                        // below.
                        let sd = &dp.d[i..i + n];
                        for ((ad, zd), &vd) in acc_d.iter_mut().zip(nan_d.iter_mut()).zip(sd) {
                            let bd = vd.is_nan();
                            *ad += if bd { 0.0 } else { c * vd };
                            *zd |= bd & sig;
                        }
                    } else {
                        for j in 0..n {
                            let x = (x0 + px + 2 * j) as isize;
                            let (qx, qy) = (reflect(x + t.dx, w), reflect(y + t.dy, h));
                            let r = qy - dp.qa;
                            let (vd, vp) = if r >= 0 && (r as usize) < dp.rows {
                                let i = r as usize * w2 + (qx as usize >> 1);
                                (dp.d[i], dp.p[i])
                            } else {
                                (f32::NAN, f32::NAN)
                            };
                            if vd.is_nan() {
                                nan_d[j] |= sig;
                            } else {
                                acc_d[j] += c * vd;
                            }
                            if vp.is_nan() {
                                nan_p[j] |= sig;
                            } else {
                                acc_p[j] += c * vp;
                            }
                        }
                    }
                }
                if inner {
                    // A site whose difference leans on a pinned sample: its
                    // plain colours, tap by tap in order, as above.
                    for j in 0..n {
                        if !nan_d[j] {
                            continue;
                        }
                        for t in &st.taps {
                            let Some(dp) = dplanes[t.k].as_ref() else {
                                continue;
                            };
                            let x = (x0 + px + 2 * j) as isize + t.dx;
                            let vp = dp.p[(y + t.dy - dp.qa) as usize * w2 + (x as usize >> 1)];
                            if vp.is_nan() {
                                nan_p[j] |= t.sig;
                            } else {
                                acc_p[j] += t.c * vp;
                            }
                        }
                    }
                }
                for j in 0..n {
                    outv[yy * cols + px + 2 * j] = if !nan_d[j] {
                        acc_d[j]
                    } else if !nan_p[j] {
                        acc_p[j]
                    } else {
                        f32::NAN
                    };
                }
            }
        }
    }
    let mut vals: [Vec<u16>; 4] = std::array::from_fn(|_| vec![0u16; rows * cols]);
    // `(l.black + v).round().clamp(0, top)`, row by row so it vectorizes:
    // for a value at or above zero, rounding half away from zero is the
    // truncation plus one where the fraction is at least a half (exact in
    // this range); below zero any result clamps to zero, as the round's.
    use round_clamp_fast as round_clamp;
    // The result is a whole number in `0..=top`: its integer, unchecked.
    #[inline(always)]
    fn int(v: f32) -> i32 {
        // SAFETY: `round_clamp_fast` returns a finite whole number in
        // `0..=top` (at most 2^17 here), which an i32 holds.
        unsafe { v.to_int_unchecked::<i32>() }
    }
    // Which value each virtual member takes at a site, by the site's row
    // and column parity: red, blue, or the first or second green half.
    let which: [[[u8; 4]; 2]; 2] = std::array::from_fn(|py| {
        std::array::from_fn(|px| {
            let mut first_green = true;
            std::array::from_fn(|j| {
                let (ox, oy) = OUTPUT_OFFSETS[j];
                match cfa_colour(px as isize + ox, py as isize + oy) {
                    0 => 0,
                    2 => 2,
                    _ => {
                        let v = if first_green { 1 } else { 3 };
                        first_green = false;
                        v
                    }
                }
            })
        })
    });
    let (black, wbr, wbg, wbb) = (l.black, l.wb[0], l.wb[1], l.wb[2]);
    let mut er = vec![0u16; cols];
    let mut eb = vec![0u16; cols];
    let mut ga = vec![0u16; cols];
    let mut gb = vec![0u16; cols];
    for yy in 0..rows {
        let py = (y0 + yy) % 2;
        let row = yy * cols..(yy + 1) * cols;
        for (e, &r) in er.iter_mut().zip(&red[row.clone()]) {
            let v = int(round_clamp(black + r / wbr, top)) as u16;
            *e = if r.is_nan() { clip_u16 } else { v };
        }
        for (e, &b) in eb.iter_mut().zip(&blue[row.clone()]) {
            let v = int(round_clamp(black + b / wbb, top)) as u16;
            *e = if b.is_nan() { clip_u16 } else { v };
        }
        // Green over its two virtual samples, keeping half a DN in their
        // mean.
        for ((a, z), &g) in ga.iter_mut().zip(gb.iter_mut()).zip(&greens[row.clone()]) {
            let gr = g / wbg;
            let twice = int(round_clamp(2.0 * (black + gr), 2.0 * top)) as u32;
            let nan = gr.is_nan();
            *a = if nan { clip_u16 } else { (twice / 2) as u16 };
            *z = if nan {
                clip_u16
            } else {
                (twice - twice / 2) as u16
            };
        }
        for (j, v) in vals.iter_mut().enumerate() {
            let src = |p: u8| -> &[u16] {
                match p {
                    0 => &er,
                    2 => &eb,
                    1 => &ga,
                    _ => &gb,
                }
            };
            // Columns of even parity take one value, odd the other.
            let (se, so) = (src(which[py][0][j]), src(which[py][1][j]));
            let dst = &mut v[row.clone()];
            for ((d, e), o) in dst.chunks_mut(2).zip(se.chunks(2)).zip(so.chunks(2)) {
                d[0] = e[0];
                if let (Some(d1), Some(o1)) = (d.get_mut(1), o.get(1)) {
                    *d1 = *o1;
                }
            }
        }
    }

    let stats = (0..cols.div_ceil(TILE))
        .map(|tt| {
            let tx0 = tt * TILE;
            let tcols = TILE.min(cols - tx0);
            let own = if rs.len() == 1 { 0 } else { tt };
            let (rs, bs) = (&rs[own], &bs[own]);
            let (mut rq, mut bq, mut n, mut nclip) = (0f64, 0f64, 0u64, 0u64);
            for yy in 0..rows {
                for xx in 0..tcols {
                    let p = (yy % 2) * 2 + xx % 2;
                    let i = yy * cols + tx0 + xx;
                    rq += f64::from(rs[p].sq);
                    bq += f64::from(bs[p].sq);
                    n += 1;
                    if greens[i].is_nan() || red[i].is_nan() || blue[i].is_nan() {
                        nclip += 1;
                    }
                }
            }
            (rq, bq, n, nclip)
        })
        .collect();
    (vals, stats)
}

#[cfg(test)]
mod row_term_tests {
    use super::*;

    const W: usize = 768;
    const H: usize = 512;
    const PAD: usize = 8;

    /// SplitMix64, the same on every platform.
    struct Rng(u64);
    impl Rng {
        fn u(&mut self) -> f64 {
            self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = self.0;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        }
        fn normal(&mut self) -> f64 {
            let u1 = self.u().max(1e-300);
            let u2 = self.u();
            (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
        }
    }

    /// Glints (Gaussian spots, sigma 1 px) on a dark ground, `rows_with` the
    /// fraction of the frame's height (from the top) that holds any.
    fn glints(seed: u64, rows_with: f64) -> Vec<(f64, f64, f64)> {
        let mut r = Rng(seed);
        (0..900)
            .map(|_| {
                (
                    24.0 + r.u() * (W as f64 - 48.0),
                    24.0 + r.u() * (rows_with * H as f64 - 48.0),
                    600.0 + 3000.0 * r.u(),
                )
            })
            .collect()
    }

    /// A short member: photosite `q` sees the scene at `q - shift - s(q.y)`,
    /// read noise and shot noise of a few electrons per DN.
    fn frame(
        spots: &[(f64, f64, f64)],
        shift: [f64; 2],
        s: &dyn Fn(f64) -> [f64; 2],
        seed: u64,
    ) -> strehl_raw::Frame {
        let (stride, bh) = (W + 2 * PAD, H + 2 * PAD);
        let mut data = vec![0u16; stride * bh];
        let mut img = vec![0f64; stride * bh];
        for by in 0..bh {
            let y = by as f64 - PAD as f64;
            let d = s(y);
            let (cx, cy) = (shift[0] + d[0], shift[1] + d[1]);
            for &(gx, gy, a) in spots {
                let sy = y - cy - gy;
                if sy.abs() > 6.0 {
                    continue;
                }
                let x0 = ((gx + cx) as isize - 6).max(-(PAD as isize));
                let x1 = ((gx + cx) as isize + 6).min((W + PAD - 1) as isize);
                for x in x0..=x1 {
                    let sx = x as f64 - cx - gx;
                    img[by * stride + (x + PAD as isize) as usize] +=
                        a * (-0.5 * (sx * sx + sy * sy)).exp();
                }
            }
        }
        let mut r = Rng(seed);
        for (v, s) in data.iter_mut().zip(&img) {
            let n = r.normal() * (4.0 + 0.25 * s).sqrt();
            *v = (512.0 + s + n).round().clamp(0.0, 16383.0) as u16;
        }
        strehl_raw::Frame {
            data,
            stride,
            buffer_height: bh,
            active: strehl_raw::Region {
                x: PAD,
                y: PAD,
                width: W,
                height: H,
            },
            levels: strehl_core::noise::Levels {
                black: 512.0,
                white: 15360.0,
            },
            iso: Some(100.0),
            wb_coeffs: [2.0, 1.0, 1.5, f32::NAN],
            xyz_to_cam_rgbe: [[0.0; 3]; 4],
            color_matrices: Vec::new(),
            camera: "synthetic".into(),
            path: std::path::PathBuf::from(format!("row-term-{seed}")),
        }
    }

    fn fit_at(shift: [f64; 2]) -> MemberFit {
        let o = (shift[0].round() as isize, shift[1].round() as isize);
        MemberFit {
            offset: o,
            residual: [shift[0] - o.0 as f64, shift[1] - o.1 as f64],
            structure: 1.0,
            gain: 1.0,
        }
    }

    fn rms_error(t: &RowTerm, want: &dyn Fn(f64) -> [f64; 2], rows: std::ops::Range<usize>) -> f64 {
        let n = rows.len() as f64;
        (rows
            .map(|y| {
                let (a, b) = (t.at(y as f64), want(y as f64));
                (a[0] - b[0]).powi(2) + (a[1] - b[1]).powi(2)
            })
            .sum::<f64>()
            / n)
            .sqrt()
    }

    /// The planted control: a member whose rows move by a sinusoid of
    /// 0.12 px (one cycle over the frame, the rig's measured size) has it
    /// read back; a member that did not move reads nothing; and where no
    /// glint lies the term returns to the whole-frame shift rather than
    /// extending the slope measured above.
    #[test]
    fn a_planted_row_motion_is_read_back_and_bounded() {
        let spots = glints(5, 1.0);
        let still = |_y: f64| [0.0, 0.0];
        let wave = |y: f64| {
            let p = std::f64::consts::TAU * y / H as f64;
            [0.06 * (p + 1.0).sin(), 0.12 * p.sin()]
        };
        let first = frame(&spots, [0.0, 0.0], &still, 11);
        let whole = [1.0, 0.0];
        let moved = frame(&spots, whole, &wave, 12);
        let quiet = frame(&spots, [0.0, 1.0], &still, 13);
        let fits = [fit_at(whole), fit_at([0.0, 1.0])];
        let t = measure_row_terms(&first, &[moved, quiet], &fits);
        let (tm, tq) = (t[0].expect("measured"), t[1].expect("measured"));
        let e = rms_error(&tm, &wave, 40..H - 40);
        let size = rms_error(&tm, &still, 40..H - 40);
        let q = rms_error(&tq, &still, 40..H - 40);
        eprintln!("row term: planted error {e:.4} px (read {size:.4} px), still member {q:.4} px");
        assert!(e < 0.03, "planted wave read back within 0.03 px: {e}");
        assert!(size > 0.07, "the plant is read, not shrunk away: {size}");
        assert!(q < 0.02, "a still member reads no row motion: {q}");
        // Glints only in the top third: the slope there is not carried down.
        let top = glints(7, 0.33);
        let slope = |y: f64| [0.0, 0.4 * y / H as f64];
        let first = frame(&top, [0.0, 0.0], &still, 21);
        let moved = frame(&top, whole, &slope, 22);
        let t = measure_row_terms(&first, &[moved], &[fit_at(whole)])[0].expect("measured");
        let bottom = t.at(H as f64 - 1.0);
        let affine = 0.4 * (H as f64 - 1.0) / H as f64;
        eprintln!("row term: bottom {bottom:?}, an extended slope would read about {affine:.3}");
        assert!(bottom[1].abs() < 0.5 * affine, "{bottom:?}");
        assert!(
            t.knots
                .iter()
                .all(|k| k.iter().all(|v| v.abs() <= ROW_BOUND as f32))
        );
    }

    /// The posterior is the plain Gaussian-process mean: one measurement at
    /// the knot it sits on is shrunk by `amplitude^2 / (amplitude^2 + se^2)`.
    #[test]
    fn one_strip_is_shrunk_by_its_standard_error() {
        let h = 3200.0;
        let t = row_posterior(&[(1600.0, [0.1, -0.1], 0.1)], h);
        let k = ROW_AMPLITUDE.powi(2) / (ROW_AMPLITUDE.powi(2) + 0.01);
        let mid = t.at(1600.0);
        assert!(
            (mid[0] - 0.1 * k).abs() < 1e-6 && (mid[1] + 0.1 * k).abs() < 1e-6,
            "{mid:?}"
        );
        // Over three correlation lengths away it is back near zero.
        assert!(t.at(0.0)[0].abs() < 1e-3);
    }
}

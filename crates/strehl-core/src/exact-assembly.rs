//! The exact assembly of a four-shot group from where its shots landed
//! (frontier plan P4 steps 3 to 5, `STREHL_PIXEL_SHIFT_ASSEMBLY=exact`).
//!
//! Each member samples a colour on lattices of period two photosites. At the
//! nominal places the four red (or blue) lattices tile the plane and the
//! eight green ones tile it twice; with a member displaced they no longer
//! do. The picture is band-limited (nothing above [`FCUT`] cycles a
//! photosite), so the colour at an output site is estimated from every
//! sample of that colour near it, where those samples really are:
//!
//! ```text
//! w = inv(C + s2 I) c,  sum(w) = 1    C[i, j] = k(p_i - p_j),  c[i] = k(p_i - q)
//! ```
//!
//! with `p_i` the samples' scene positions inside the support, `q` the output
//! site, `k` the autocorrelation of a picture whose spectrum is the prior
//! [`PRIOR_F`] / [`PRIOR_S`] (signal over one sample's noise, nothing above
//! the cut), `s2` the regulariser in the prior's units and the sum
//! constraint that of ordinary kriging (a level passes unchanged). This is
//! the form lane p4-proto built in Python (`experiments/frontier-impl-
//! 2026-12-10/p4-proto/kernel.py`) and its review settled
//! (`reviews/p4-proto.md`): the prior's shape, not a flat spectrum (it passes
//! a plant and is several times noisier at real positions); `s2` between
//! 0.01 and 0.03, not the Wiener value 1 (that softens a perfect group,
//! differently from group to group); green over a radius of 3.5 photosites
//! (2.5 leaves green up to 40 % over the bound), red and blue over 2.5.
//!
//! The kernel depends on the members' positions and the output site's
//! parity, not on the site: one small table a group and colour
//! ([`design_group`]), or one a block where a member's position varies
//! across the frame ([`KernelGrid`]). [`assemble_band`] applies it.
//!
//! What a design also returns and what it is used for:
//!
//! - **Noise gain** (`sum w^2`, the estimate's variance in single samples).
//!   Its ratio to the same design at the nominal places is the plane's noise
//!   factor ([`GroupKernels::noise_factor`]): 1.00 for a perfect group.
//! - **Near-coincident members.** Where a member sits near another's parity
//!   red or blue loses a lattice and the gain rises steeply (64 at 0.02
//!   photosite from it with `s2 = 0.01`; the review's `design.py`). Then
//!   `s2` is raised along [`Settings::s2_ladder`] until every parity's gain
//!   is at most [`Settings::gain_limit`] (4, the specification's figure)
//!   times the nominal's: the prior fills
//!   the missing parity (a demosaic of that colour for that group), and the
//!   group's report says so. When no step of the ladder gets there the group
//!   is [`ColourKernels::singular`] and the caller falls back.
//! - **Clipped samples.** A clipped value is not a measurement and must not
//!   be spread over a kernel's support. A site whose support reads a sample at
//!   or over the clip level takes its nearest samples instead (the nominal
//!   assembly's one red or blue, two greens), and is pinned when one of those
//!   is clipped ([`ColourKernels::nearest`]).
//! - **Motion inside the group that is not one shift.** [`guard`]: each
//!   member's greens against the other three members' estimate of them by
//!   the same design (leave one member out), in units of the injected noise
//!   model, per tile. The caller decides what a tile and a group may carry.
//!
//! Positions are photosites `[x, y]` in the group check's convention:
//! member `k`'s photosite `p + position` sees what member 1's `p` sees, so
//! member `k`'s photosite `q` sees member 1's `q - position`.
// `!(x < limit)` is deliberate throughout: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]
use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};

use rayon::prelude::*;

use crate::CfaPlane;
use crate::noise::NoiseModel;
use crate::pixel_shift::{MemberView, cfa_colour};

/// The optical cut the prior assumes, cycles a photosite (the restoration's
/// cutoff, R1, until it lands).
pub const FCUT: f64 = 0.47;

/// The prior spectrum: signal power over one sample's noise power, by radial
/// frequency (cycles a photosite), log-interpolated between the knots and
/// zero above [`FCUT`]. The research prototype's table
/// (`rig/exactassembly.py`, fusion.md 3.9's figures for 3.2 s through 0.35,
/// extended by hand to the cut).
pub const PRIOR_F: [f64; 10] = [
    0.0, 0.05, 0.10, 0.175, 0.225, 0.275, 0.325, 0.375, 0.425, 0.47,
];
pub const PRIOR_S: [f64; 10] = [
    1e5, 5000.0, 1858.0, 793.0, 539.0, 183.0, 44.0, 10.0, 3.0, 1.0,
];

/// The autocorrelation's table: [`RHO_STEPS`] + 1 frequencies from 0 to the
/// cut for the Hankel transform, and [`R_STEPS`] + 1 distances from 0 to
/// [`R_MAX`] photosites (linear interpolation between, the end value past
/// it): the prototype's grids.
const RHO_STEPS: usize = 4000;
const R_STEPS: usize = 6400;
const R_MAX: f64 = 16.0;

/// Which spectrum the kernel assumes.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Prior {
    /// [`PRIOR_F`] / [`PRIOR_S`] (the design the engine uses).
    Scene,
    /// Flat to the cut (a jinc), normalised to 1 at zero: a control that
    /// passes a plant and fails on noise at real positions.
    Flat,
}

/// The design's settings.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Settings {
    /// The regulariser, in the prior's units (one sample's noise over the
    /// signal at the prior's level).
    pub s2: f64,
    /// Support radius by colour `[red, green, blue]`, photosites.
    pub radius: [f64; 3],
    pub prior: Prior,
    /// Values `s2` is raised to, in turn, for a colour whose gain at some
    /// parity exceeds [`Self::gain_limit`] times the nominal's.
    pub s2_ladder: [f64; 3],
    /// The largest gain any parity may have, over the nominal places' mean
    /// gain of that colour. 4 is the specification's figure (step 5); the
    /// worst real group of `stillD` (g29, red bound 2.35) stays under it at
    /// the base `s2`, so its error is not traded for noise (a limit of 2
    /// raised its `s2` and its error at 0.30-0.35 cycles from 7e-4 to
    /// 1.3e-2 on an even ring of sinusoids: this file's tests).
    pub gain_limit: f64,
}

/// The settings a render uses. `s2 = 0.03`: the review's rule, the largest
/// `s2` whose transfer at the nominal places is at least 0.99 to 0.35 cycles
/// a photosite (0.998 at 0.30-0.35 for red), with the same noise-free error
/// as 0.01 on scene, flat and steep spectra and less noise in green.
pub const SETTINGS: Settings = Settings {
    s2: 0.03,
    radius: [2.5, 3.5, 2.5],
    prior: Prior::Scene,
    s2_ladder: [0.1, 0.3, 1.0],
    gain_limit: 4.0,
};

/// A group is assembled at its nominal places (the default assembly) when
/// every member is within this distance of a whole photosite: there the
/// kernel and the nominal assembly agree within a tenth of the sensor's
/// noise (the review's `near_nominal.py`: 0.03 fails, 0.01 holds).
pub const NOMINAL_TOLERANCE: f64 = 0.01;

/// The canonical nominal places of a four-shot group (every parity once).
pub const NOMINAL: [[f64; 2]; 4] = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]];

/// Bessel function of the first kind, order zero: its power series below
/// 16 (at most about five digits of cancellation there) and its Hankel
/// asymptotic expansion, optimally truncated, above (smallest term under
/// 1e-13 there). Agrees with the series to about 1e-11 at the seam.
pub fn bessel_j0(x: f64) -> f64 {
    let x = x.abs();
    if x < 16.0 {
        let q = 0.25 * x * x;
        let (mut term, mut sum) = (1.0f64, 1.0f64);
        let mut k = 1.0f64;
        loop {
            term *= -q / (k * k);
            sum += term;
            if term.abs() < 1e-17 * sum.abs().max(1e-300) && k > q.sqrt() {
                break;
            }
            k += 1.0;
            if k > 200.0 {
                break;
            }
        }
        return sum;
    }
    // J0(x) = sqrt(2 / (pi x)) (P cos(chi) - Q sin(chi)), chi = x - pi / 4,
    // with a_k = prod_{j=1..k} (-(2j - 1)^2) / (k! 8^k) and
    // P = sum_k (-1)^k a_{2k} / x^{2k}, Q = sum_k (-1)^k a_{2k+1} / x^{2k+1}.
    let (mut p, mut q) = (0.0f64, 0.0f64);
    let mut a = 1.0f64; // a_k / x^k
    let mut last = f64::INFINITY;
    for k in 0..60usize {
        if k > 0 {
            let j = k as f64;
            a *= -(2.0 * j - 1.0) * (2.0 * j - 1.0) / (j * 8.0 * x);
        }
        if a.abs() > last {
            break;
        }
        last = a.abs();
        let sign = if (k / 2) % 2 == 0 { 1.0 } else { -1.0 };
        if k % 2 == 0 {
            p += sign * a;
        } else {
            q += sign * a;
        }
        if a.abs() < 1e-18 {
            break;
        }
    }
    let chi = x - std::f64::consts::FRAC_PI_4;
    (2.0 / (std::f64::consts::PI * x)).sqrt() * (p * chi.cos() - q * chi.sin())
}

/// `np.linspace(0, stop, steps + 1)[i]`.
#[inline]
fn linspace(stop: f64, steps: usize, i: usize) -> f64 {
    if i == steps {
        stop
    } else {
        i as f64 * (stop / steps as f64)
    }
}

/// `np.interp(x, xp, fp)` (clamped at the ends).
fn interp(x: f64, xp: &[f64], fp: &[f64]) -> f64 {
    if x <= xp[0] {
        return fp[0];
    }
    let n = xp.len();
    if x >= xp[n - 1] {
        return fp[n - 1];
    }
    let i = xp.partition_point(|v| *v <= x) - 1;
    let t = (x - xp[i]) / (xp[i + 1] - xp[i]);
    fp[i] + t * (fp[i + 1] - fp[i])
}

/// The prior's spectrum at radial frequency `rho` (to the cut).
fn spectrum(prior: Prior, rho: f64) -> f64 {
    match prior {
        Prior::Flat => 1.0,
        Prior::Scene => {
            let logs = PRIOR_S.map(f64::ln);
            interp(rho, &PRIOR_F, &logs).exp()
        }
    }
}

/// The autocorrelation at the table's distances:
/// `k(r) = 2 pi int_0^FCUT S(rho) J0(2 pi rho r) rho drho`, trapezoidal over
/// the table's frequencies (the flat prior normalised to 1 at zero).
fn build_table(prior: Prior) -> Vec<f64> {
    let rho: Vec<f64> = (0..=RHO_STEPS)
        .map(|i| linspace(FCUT, RHO_STEPS, i))
        .collect();
    let s: Vec<f64> = rho.iter().map(|&r| spectrum(prior, r)).collect();
    let one = |j: usize| -> f64 {
        let r = linspace(R_MAX, R_STEPS, j);
        let f = |i: usize| s[i] * bessel_j0(2.0 * std::f64::consts::PI * rho[i] * r) * rho[i];
        let mut acc = 0.0;
        let mut prev = f(0);
        for i in 1..=RHO_STEPS {
            let cur = f(i);
            acc += (rho[i] - rho[i - 1]) * (prev + cur) / 2.0;
            prev = cur;
        }
        2.0 * std::f64::consts::PI * acc
    };
    // Plain scoped threads, not the rayon pool: the table is built inside
    // a `OnceLock` that rayon tasks also read, and a worker waiting on its
    // own parallel loop could steal such a task and wait on the lock it
    // holds (a deadlock, met in this lane's first CLI tests).
    let mut k = vec![0f64; R_STEPS + 1];
    let parts = std::thread::available_parallelism()
        .map_or(4, |n| n.get())
        .clamp(1, 16);
    let chunk = (R_STEPS + 1).div_ceil(parts);
    std::thread::scope(|sc| {
        for (c, part) in k.chunks_mut(chunk).enumerate() {
            let one = &one;
            sc.spawn(move || {
                for (i, v) in part.iter_mut().enumerate() {
                    *v = one(c * chunk + i);
                }
            });
        }
    });
    if prior == Prior::Flat {
        let k0 = k[0];
        for v in &mut k {
            *v /= k0;
        }
    }
    k
}

fn table(prior: Prior) -> &'static [f64] {
    static SCENE: OnceLock<Vec<f64>> = OnceLock::new();
    static FLAT: OnceLock<Vec<f64>> = OnceLock::new();
    match prior {
        Prior::Scene => SCENE.get_or_init(|| build_table(Prior::Scene)),
        Prior::Flat => FLAT.get_or_init(|| build_table(Prior::Flat)),
    }
}

/// The prior's autocorrelation at distance `r` photosites.
pub fn autocorrelation(prior: Prior, r: f64) -> f64 {
    let t = table(prior);
    let u = r.abs() / (R_MAX / R_STEPS as f64);
    if !(u < R_STEPS as f64) {
        return t[R_STEPS];
    }
    let i = u.floor() as usize;
    // `np.interp` on the table's own abscissae.
    let (x0, x1) = (linspace(R_MAX, R_STEPS, i), linspace(R_MAX, R_STEPS, i + 1));
    let f = (r.abs() - x0) / (x1 - x0);
    t[i] + f * (t[i + 1] - t[i])
}

/// One tap of a design: member, photosite offset from the anchor, weight.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Tap {
    pub member: usize,
    pub dx: isize,
    pub dy: isize,
    pub w: f64,
}

/// A kernel and what its design predicts.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Design {
    pub taps: Vec<Tap>,
    /// `sum w^2`: the estimate's variance in single samples (before the
    /// members' exposure gains).
    pub gain: f64,
    /// Predicted interpolation error variance over the signal variance.
    pub error: f64,
    pub s2: f64,
}

/// Every sample of `colour` from the members `use_member` admits whose scene
/// point lies within `radius` of `out` (member 1's coordinates): taps
/// relative to the integer `anchor`, and positions relative to `out`.
/// Ordered by member, row, column.
fn samples(
    pos: &[[f64; 2]],
    use_member: &dyn Fn(usize) -> bool,
    colour: usize,
    out: [f64; 2],
    anchor: [isize; 2],
    radius: f64,
) -> Vec<(usize, isize, isize, [f64; 2])> {
    let mut v = Vec::with_capacity(96);
    for (k, p) in pos.iter().enumerate() {
        if !use_member(k) {
            continue;
        }
        // Member k's photosite q sees out when q = out + p.
        let c = [out[0] + p[0], out[1] + p[1]];
        let (x0, x1) = (
            (c[0] - radius).ceil() as isize,
            (c[0] + radius).floor() as isize,
        );
        let (y0, y1) = (
            (c[1] - radius).ceil() as isize,
            (c[1] + radius).floor() as isize,
        );
        for qy in y0..=y1 {
            for qx in x0..=x1 {
                if cfa_colour(qx, qy) != colour {
                    continue;
                }
                let rel = [qx as f64 - c[0], qy as f64 - c[1]];
                if rel[0] * rel[0] + rel[1] * rel[1] <= radius * radius {
                    v.push((k, qx - anchor[0], qy - anchor[1], rel));
                }
            }
        }
    }
    v
}

/// Solve `a x = b` in place (Gaussian elimination, partial pivoting);
/// `None` when singular.
fn solve(mut a: Vec<f64>, mut b: Vec<f64>, n: usize) -> Option<Vec<f64>> {
    for col in 0..n {
        let p = (col..n).max_by(|&i, &j| a[i * n + col].abs().total_cmp(&a[j * n + col].abs()))?;
        if !(a[p * n + col].abs() > 1e-300) {
            return None;
        }
        if p != col {
            for j in 0..n {
                a.swap(col * n + j, p * n + j);
            }
            b.swap(col, p);
        }
        let d = a[col * n + col];
        for i in col + 1..n {
            let f = a[i * n + col] / d;
            if f != 0.0 {
                for j in col..n {
                    a[i * n + j] -= f * a[col * n + j];
                }
                b[i] -= f * b[col];
            }
        }
    }
    let mut x = vec![0f64; n];
    for i in (0..n).rev() {
        let mut s = b[i];
        for j in i + 1..n {
            s -= a[i * n + j] * x[j];
        }
        x[i] = s / a[i * n + i];
    }
    x.iter().all(|v| v.is_finite()).then_some(x)
}

/// The kriging design over samples of `colour` from the admitted members
/// around scene point `out`, taps relative to `anchor` (see the module).
#[allow(clippy::too_many_arguments)]
pub fn design_at(
    pos: &[[f64; 2]],
    use_member: &dyn Fn(usize) -> bool,
    colour: usize,
    out: [f64; 2],
    anchor: [isize; 2],
    radius: f64,
    s2: f64,
    prior: Prior,
) -> Option<Design> {
    let sm = samples(pos, use_member, colour, out, anchor, radius);
    let n = sm.len();
    if n == 0 {
        return None;
    }
    let m = n + 1;
    let mut a = vec![0f64; m * m];
    let mut b = vec![0f64; m];
    for i in 0..n {
        for j in 0..n {
            let d = (sm[i].3[0] - sm[j].3[0]).hypot(sm[i].3[1] - sm[j].3[1]);
            a[i * m + j] = autocorrelation(prior, d);
        }
        a[i * m + i] += s2;
        a[i * m + n] = 1.0;
        a[n * m + i] = 1.0;
        b[i] = autocorrelation(prior, sm[i].3[0].hypot(sm[i].3[1]));
    }
    b[n] = 1.0;
    let c = b[..n].to_vec();
    let x = solve(a, b, m)?;
    let k0 = autocorrelation(prior, 0.0);
    let wc: f64 = x[..n].iter().zip(&c).map(|(w, c)| w * c).sum();
    let error = (k0 - wc - x[n]) / k0;
    let taps: Vec<Tap> = sm
        .iter()
        .zip(&x)
        .map(|(s, &w)| Tap {
            member: s.0,
            dx: s.1,
            dy: s.2,
            w,
        })
        .collect();
    let gain = taps.iter().map(|t| t.w * t.w).sum();
    Some(Design {
        taps,
        gain,
        error,
        s2,
    })
}

/// The design for output parity `(px, py)` of `colour` on member 1's grid,
/// every member admitted.
pub fn design(
    pos: &[[f64; 2]],
    colour: usize,
    (px, py): (usize, usize),
    radius: f64,
    s2: f64,
    prior: Prior,
) -> Option<Design> {
    let o = [px as isize, py as isize];
    design_at(
        pos,
        &|_| true,
        colour,
        [o[0] as f64, o[1] as f64],
        o,
        radius,
        s2,
        prior,
    )
}

/// A kernel as applied: taps with each member's inverse exposure gain
/// folded into the weight, `f32`.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Applied {
    pub taps: Vec<(usize, isize, isize)>,
    pub w: Vec<f32>,
}

impl Applied {
    fn of(taps: &[Tap], inv: &[f64; 4]) -> Self {
        Self {
            taps: taps.iter().map(|t| (t.member, t.dx, t.dy)).collect(),
            w: taps.iter().map(|t| (t.w * inv[t.member]) as f32).collect(),
        }
    }

    /// The largest reach of a tap, photosites.
    fn reach(&self) -> isize {
        self.taps
            .iter()
            .map(|t| t.1.abs().max(t.2.abs()))
            .max()
            .unwrap_or(0)
    }
}

/// One colour's kernels of a group (at one block).
#[derive(Clone, Debug, Default)]
pub struct ColourKernels {
    /// By output parity `py * 2 + px`.
    pub parity: [Design; 4],
    pub applied: [Applied; 4],
    /// The nearest samples (one red or blue, two greens), for a site whose
    /// support reads a clipped sample.
    pub nearest: [Applied; 4],
    /// The `s2` the colour was designed with (raised from
    /// [`Settings::s2`] near a lost parity).
    pub s2: f64,
    /// Mean over the parities of `sum w^2`, and its largest.
    pub gain: f64,
    pub worst_gain: f64,
    /// The same mean at the nominal places (`s2` unraised).
    pub nominal_gain: f64,
    /// Whether no step of the ladder brought the worst parity's gain under
    /// the limit.
    pub singular: bool,
}

/// A group's kernels (at one block), red, green, blue.
#[derive(Clone, Debug, Default)]
pub struct GroupKernels {
    pub colour: [ColourKernels; 3],
    /// Leave one member out: member `m`'s greens (its photosites `(1, 0)`
    /// and `(0, 1)` of a cell, then by whole cells) from the other members'
    /// greens, gains folded ([`guard`]).
    pub loo: [[Applied; 2]; 4],
    pub loo_gain: [[f64; 2]; 4],
    /// The members' positions designed for, and their inverse exposure
    /// gains (folded into every applied weight).
    pub positions: [[f64; 2]; 4],
    pub inv: [f32; 4],
    /// The largest tap reach, photosites.
    pub reach: isize,
}

impl GroupKernels {
    /// The colour's noise over the same design's at the nominal places
    /// (1.00 for a perfect group).
    pub fn noise_factor(&self, colour: usize) -> f64 {
        let c = &self.colour[colour];
        c.gain / c.nominal_gain
    }

    /// Whether any colour is [`ColourKernels::singular`].
    pub fn singular(&self) -> bool {
        self.colour.iter().any(|c| c.singular)
    }

    /// Whether `s2` was raised for any colour (a filled parity).
    pub fn raised(&self, settings: &Settings) -> bool {
        self.colour.iter().any(|c| c.s2 != settings.s2)
    }
}

/// The nominal places' mean gain per colour under `settings` (once a
/// process per settings).
pub fn nominal_gains(settings: &Settings) -> [f64; 3] {
    static CACHE: OnceLock<Mutex<HashMap<Vec<u64>, [f64; 3]>>> = OnceLock::new();
    let key: Vec<u64> = [settings.s2]
        .iter()
        .chain(settings.radius.iter())
        .map(|v| v.to_bits())
        .chain(std::iter::once(settings.prior as u64))
        .collect();
    let cache = CACHE.get_or_init(Default::default);
    if let Some(g) = cache.lock().unwrap().get(&key) {
        return *g;
    }
    let g = [0usize, 1, 2].map(|c| {
        (0..4)
            .map(|p| {
                design(
                    &NOMINAL,
                    c,
                    (p % 2, p / 2),
                    settings.radius[c],
                    settings.s2,
                    settings.prior,
                )
                .map_or(f64::NAN, |d| d.gain)
            })
            .sum::<f64>()
            / 4.0
    });
    cache.lock().unwrap().insert(key, g);
    g
}

/// The nearest samples of `colour` to output parity `(px, py)`: one (red,
/// blue) or two (green), equal weights.
fn nearest(pos: &[[f64; 2]], colour: usize, (px, py): (usize, usize)) -> Vec<Tap> {
    let o = [px as isize, py as isize];
    let mut sm = samples(pos, &|_| true, colour, [o[0] as f64, o[1] as f64], o, 2.5);
    sm.sort_by(|a, b| {
        (a.3[0].hypot(a.3[1]))
            .total_cmp(&b.3[0].hypot(b.3[1]))
            .then(a.0.cmp(&b.0))
    });
    let take = if colour == 1 { 2 } else { 1 };
    let mut taps: Vec<Tap> = sm
        .iter()
        .take(take)
        .map(|s| Tap {
            member: s.0,
            dx: s.1,
            dy: s.2,
            w: 1.0 / take as f64,
        })
        .collect();
    taps.sort_by_key(|t| (t.member, t.dy, t.dx));
    taps
}

/// A group's kernels at the members' positions `pos` (member 1 at zero) and
/// exposure gains `gains` (flux over member 1's).
pub fn design_group(pos: &[[f64; 2]; 4], gains: &[f64; 4], settings: &Settings) -> GroupKernels {
    let inv = gains.map(|g| 1.0 / g);
    let nominal = nominal_gains(settings);
    let colour: [ColourKernels; 3] = std::array::from_fn(|c| {
        let one = |s2: f64| -> [Design; 4] {
            std::array::from_fn(|p| {
                design(
                    pos,
                    c,
                    (p % 2, p / 2),
                    settings.radius[c],
                    s2,
                    settings.prior,
                )
                .unwrap_or_default()
            })
        };
        let worst = |d: &[Design; 4]| d.iter().map(|d| d.gain).fold(0.0, f64::max);
        let limit = settings.gain_limit * nominal[c];
        let mut s2 = settings.s2;
        let mut d = one(s2);
        let ok = |d: &[Design; 4]| d.iter().all(|d| !d.taps.is_empty()) && !(worst(d) > limit);
        let mut singular = !ok(&d);
        if singular {
            for &next in &settings.s2_ladder {
                if next <= s2 {
                    continue;
                }
                s2 = next;
                d = one(s2);
                if ok(&d) {
                    singular = false;
                    break;
                }
            }
        }
        let applied = std::array::from_fn(|p| Applied::of(&d[p].taps, &inv));
        let near = std::array::from_fn(|p| Applied::of(&nearest(pos, c, (p % 2, p / 2)), &inv));
        ColourKernels {
            gain: d.iter().map(|d| d.gain).sum::<f64>() / 4.0,
            worst_gain: worst(&d),
            nominal_gain: nominal[c],
            parity: d,
            applied,
            nearest: near,
            s2,
            singular,
        }
    });
    let mut loo: [[Applied; 2]; 4] = Default::default();
    let mut loo_gain = [[0f64; 2]; 4];
    for m in 0..4 {
        for (j, site) in [[1isize, 0isize], [0, 1]].into_iter().enumerate() {
            // Member m's photosite `site` sees member 1's `site - pos[m]`.
            let out = [site[0] as f64 - pos[m][0], site[1] as f64 - pos[m][1]];
            if let Some(d) = design_at(
                pos,
                &|k| k != m,
                1,
                out,
                site,
                settings.radius[1],
                settings.s2,
                settings.prior,
            ) {
                loo_gain[m][j] = d.gain;
                loo[m][j] = Applied::of(&d.taps, &inv);
            }
        }
    }
    let reach = colour
        .iter()
        .flat_map(|c| c.applied.iter().chain(c.nearest.iter()))
        .chain(loo.iter().flatten())
        .map(Applied::reach)
        .max()
        .unwrap_or(0);
    GroupKernels {
        colour,
        loo,
        loo_gain,
        positions: *pos,
        inv: inv.map(|v| v as f32),
        reach,
    }
}

/// Side of the blocks over which a member's position is taken as constant
/// when it varies across the frame, photosites (a field of 0.01 photosite a
/// thousand moves a member by 0.005 across one).
pub const BLOCK: usize = 512;

/// A group's kernels over the frame: one set, or one a block.
#[derive(Clone, Debug)]
pub struct KernelGrid {
    /// Blocks across and down (1 x 1 for one set).
    pub cols: usize,
    pub rows: usize,
    cell: Vec<usize>,
    pub sets: Vec<GroupKernels>,
}

impl KernelGrid {
    /// One set for the whole frame.
    pub fn uniform(k: GroupKernels) -> Self {
        Self {
            cols: 1,
            rows: 1,
            cell: vec![0],
            sets: vec![k],
        }
    }

    /// A set a [`BLOCK`] of a `w x h` frame, each designed at the members'
    /// positions at the block's centre (`at(x, y)`), quantised to 1/1024
    /// photosite so that blocks with the same positions share their design.
    pub fn by_blocks(
        w: usize,
        h: usize,
        at: &(dyn Fn(f64, f64) -> [[f64; 2]; 4] + Sync),
        gains: &[f64; 4],
        settings: &Settings,
    ) -> Self {
        let (cols, rows) = (w.div_ceil(BLOCK), h.div_ceil(BLOCK));
        let q = |v: f64| (v * 1024.0).round() / 1024.0;
        let keys: Vec<[[i64; 2]; 4]> = (0..cols * rows)
            .map(|b| {
                let (bx, by) = (b % cols, b / cols);
                let cx = ((bx * BLOCK + BLOCK / 2).min(w)) as f64;
                let cy = ((by * BLOCK + BLOCK / 2).min(h)) as f64;
                at(cx, cy).map(|p| p.map(|v| (q(v) * 1024.0) as i64))
            })
            .collect();
        let mut distinct: Vec<[[i64; 2]; 4]> = keys.clone();
        distinct.sort_unstable();
        distinct.dedup();
        let sets: Vec<GroupKernels> = distinct
            .par_iter()
            .map(|k| {
                let pos = k.map(|p| p.map(|v| v as f64 / 1024.0));
                design_group(&pos, gains, settings)
            })
            .collect();
        let cell = keys
            .iter()
            .map(|k| distinct.binary_search(k).expect("a key of the list"))
            .collect();
        Self {
            cols,
            rows,
            cell,
            sets,
        }
    }

    /// The set at site `(x, y)`.
    #[inline]
    pub fn at(&self, x: usize, y: usize) -> &GroupKernels {
        let (bx, by) = (
            (x / BLOCK).min(self.cols - 1),
            (y / BLOCK).min(self.rows - 1),
        );
        &self.sets[self.cell[by * self.cols + bx]]
    }

    /// The largest reach over the sets.
    pub fn reach(&self) -> isize {
        self.sets.iter().map(|s| s.reach).max().unwrap_or(0)
    }
}

/// A coordinate outside `0..n` folded back by whole CFA periods (two
/// photosites), so the sample keeps its colour.
#[inline]
fn reflect(q: isize, n: usize) -> isize {
    let n = n as isize;
    let mut q = q;
    while q < 0 {
        q += 2;
    }
    while q >= n {
        q -= 2;
    }
    q
}

/// The members as the assembly reads them.
#[derive(Clone, Copy)]
pub struct Members<'a> {
    pub views: &'a [MemberView<'a>; 4],
    /// Black-subtracted level at or over which a sample is clipped (it no
    /// longer follows the scene).
    pub clip: f32,
}

impl Members<'_> {
    #[inline]
    fn row_base(&self, k: usize, y: isize) -> usize {
        let m = &self.views[k];
        (m.active[1] as isize + y) as usize * m.stride + m.active[0]
    }

    /// Member `k`'s black-subtracted sample at active `(x, y)`, folded into
    /// the active area by whole CFA periods.
    #[inline]
    fn at(&self, k: usize, x: isize, y: isize) -> f32 {
        let m = &self.views[k];
        let (x, y) = (reflect(x, m.active[2]), reflect(y, m.active[3]));
        f32::from(m.data[self.row_base(k, y) + x as usize]) - m.black
    }
}

/// What one band's assembly did.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct BandStats {
    /// Site-colours whose support read a clipped sample (estimated from
    /// their nearest samples), and those pinned (a nearest sample clipped).
    pub nearest: u64,
    pub pinned: u64,
    pub sites: u64,
}

/// Red, green and blue on member 1's grid over active rows `y0..y0 + rows`
/// (`rows x w` each, black-subtracted DN at member 1's exposure; `NaN` where
/// pinned).
pub fn assemble_band(
    m: &Members<'_>,
    grid: &KernelGrid,
    y0: usize,
    rows: usize,
) -> ([Vec<f32>; 3], BandStats) {
    let (w, h) = (m.views[0].active[2], m.views[0].active[3]);
    let mut out: [Vec<f32>; 3] = std::array::from_fn(|_| vec![0f32; rows * w]);
    let mut stats = BandStats::default();
    let reach = grid.reach();
    let mut acc = vec![0f32; BLOCK / 2 + 1];
    let mut bad = vec![false; BLOCK / 2 + 1];
    for yy in 0..rows {
        let y = (y0 + yy) as isize;
        let py = (y0 + yy) % 2;
        let row_inside = y >= reach && y + reach < h as isize;
        for seg in 0..w.div_ceil(BLOCK) {
            let (xa, xb) = (seg * BLOCK, ((seg + 1) * BLOCK).min(w));
            let k = grid.at(xa, y as usize);
            for (c, plane) in out.iter_mut().enumerate() {
                for px in 0..2 {
                    let p = py * 2 + px;
                    let ap = &k.colour[c].applied[p];
                    let first = xa + px;
                    if first >= xb {
                        continue;
                    }
                    let n = (xb - first).div_ceil(2);
                    let last = first + 2 * (n - 1);
                    let (acc, bad) = (&mut acc[..n], &mut bad[..n]);
                    acc.fill(0.0);
                    bad.fill(false);
                    let inside = row_inside
                        && first as isize >= reach
                        && (last as isize) + reach < w as isize;
                    for (&(km, dx, dy), &wt) in ap.taps.iter().zip(&ap.w) {
                        let view = &m.views[km];
                        if inside {
                            let base =
                                (m.row_base(km, y + dy) as isize + first as isize + dx) as usize;
                            let src = &view.data[base..base + 2 * n - 1];
                            let black = view.black;
                            for ((a, z), v) in acc
                                .iter_mut()
                                .zip(bad.iter_mut())
                                .zip(src.iter().step_by(2))
                            {
                                let v = f32::from(*v) - black;
                                let ok = v < m.clip;
                                *a += if ok { wt * v } else { 0.0 };
                                *z |= !ok;
                            }
                        } else {
                            for (i, (a, z)) in acc.iter_mut().zip(bad.iter_mut()).enumerate() {
                                let x = (first + 2 * i) as isize;
                                let v = m.at(km, x + dx, y + dy);
                                let ok = v < m.clip;
                                *a += if ok { wt * v } else { 0.0 };
                                *z |= !ok;
                            }
                        }
                    }
                    let near = &k.colour[c].nearest[p];
                    let row = &mut plane[yy * w..(yy + 1) * w];
                    for i in 0..n {
                        let x = first + 2 * i;
                        stats.sites += 1;
                        if !bad[i] {
                            row[x] = acc[i];
                            continue;
                        }
                        stats.nearest += 1;
                        let mut v = 0f32;
                        let mut pinned = false;
                        for (&(km, dx, dy), &wt) in near.taps.iter().zip(&near.w) {
                            let s = m.at(km, x as isize + dx, y + dy);
                            if !(s < m.clip) {
                                pinned = true;
                            }
                            v += wt * s;
                        }
                        if pinned {
                            stats.pinned += 1;
                            row[x] = f32::NAN;
                        } else {
                            row[x] = v;
                        }
                    }
                }
            }
        }
    }
    (out, stats)
}

/// Leave-one-member-out residuals by tile ([`guard`]).
#[derive(Clone, Debug, Default)]
pub struct Guard {
    /// Side of a tile, photosites, and tiles across and down.
    pub tile: usize,
    pub tx: usize,
    pub ty: usize,
    /// Per tile (row-major), per member: mean of `e^2 / variance` over the
    /// member's checked greens, and their count.
    pub chi: Vec<[f32; 4]>,
    pub n: Vec<[u32; 4]>,
    /// Per tile: how much a member moved by [`GUARD_DELTA`] would add to
    /// its [`Self::chi`] there, from member 1's green gradient (the mean of
    /// `|grad|^2 GUARD_DELTA^2` over the model's variance); `NaN` without
    /// samples. A tile of black ground reads near zero: it cannot show a
    /// misplacement.
    pub detail: Vec<f32>,
}

/// The movement a tile's [`Guard::detail`] is stated for, photosites.
pub const GUARD_DELTA: f32 = 0.2;

/// A tile can show a misplacement of [`GUARD_DELTA`] when its
/// [`Guard::detail`] is at least this.
pub const GUARD_DETAIL: f32 = 0.5;

/// A tile with detail disagrees when a member's [`Guard::chi`] exceeds
/// this. Set on real still groups (182 of six stacks): at 2.5 one group
/// clusters (B6 plane 7, members 2 and 4 differing along the subject's
/// edge), as at 3; at 2.0 two or three do, at 1.8 three to six.
pub const GUARD_CHI_DETAIL: f32 = 2.5;

/// The share of the tiles that can show a misplacement that may disagree,
/// scattered, before the group falls back (with at least
/// [`GUARD_CLUSTER`] of them).
pub const GUARD_SHARE: f64 = 0.10;

/// Disagreeing tiles that touch, at least this many, fall the group back.
/// On 182 real still groups the largest cluster was 1 but for one group
/// (4); on 27 still plants 3 (once, a strong texture over 10 % of the
/// frame).
pub const GUARD_CLUSTER: usize = 4;

/// A tile disagrees when a member's [`Guard::chi`] exceeds this (the
/// difference to its siblings' estimate over the noise the model predicts
/// for it; 1 for a member that is the same picture).
pub const GUARD_CHI: f32 = 3.0;

/// Fewest checked greens of a member for its tile to be judged.
pub const GUARD_MIN_SAMPLES: u32 = 64;

/// What a [`Guard`] found over the frame.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct GuardSummary {
    /// Tiles across, tiles judged (every member with enough samples), and
    /// those where a member read over [`GUARD_CHI`].
    pub tx: usize,
    pub tiles: usize,
    pub disagree: usize,
    /// Per member: the disagreeing tiles where it read the most.
    pub culprit: [usize; 4],
    /// Tiles with enough detail to show a misplacement
    /// ([`Guard::detail`] at least [`GUARD_DETAIL`]), and those among them
    /// where a member reads over [`GUARD_CHI_DETAIL`].
    pub measurable: usize,
    pub disagree_measurable: usize,
    /// The largest group of disagreeing tiles that touch (eight
    /// neighbours), tiles.
    pub largest_cluster: usize,
}

impl GuardSummary {
    /// Whether the group falls back: a cluster of at least
    /// [`GUARD_CLUSTER`] disagreeing tiles that touch, however small a share
    /// of the frame, or more than [`GUARD_SHARE`] of the tiles that can show
    /// a misplacement disagreeing. Scattered single tiles do not, unless the
    /// subject has fewer tiles with detail than a cluster
    /// ([`Self::too_small_for_a_cluster`]): then any one of them that
    /// disagrees falls the group back (the review of the guard: a subject of
    /// 0.1 % of the frame, one tile with detail, moved a whole photosite in
    /// one member, passed).
    pub fn falls_back(&self) -> bool {
        self.largest_cluster >= GUARD_CLUSTER
            || (self.measurable > 0
                && self.disagree_measurable as f64 > GUARD_SHARE * self.measurable as f64
                && self.disagree_measurable >= GUARD_CLUSTER)
            || (self.too_small_for_a_cluster() && self.disagree_measurable > 0)
    }

    /// Fewer tiles with detail than [`GUARD_CLUSTER`]: the cluster and share
    /// rules cannot speak, so [`Self::falls_back`] judges tile by tile.
    pub fn too_small_for_a_cluster(&self) -> bool {
        self.measurable < GUARD_CLUSTER
    }

    /// Whether the guard could judge movement at all (some tile with
    /// detail). A group it could not judge is not shown to be still; its
    /// record and line say so.
    pub fn judged(&self) -> bool {
        self.measurable > 0
    }
}

impl Guard {
    /// Count the tiles that disagree ([`GUARD_CHI`]) among those judged,
    /// among those with detail, and their largest cluster.
    pub fn summary(&self, min_samples: u32) -> GuardSummary {
        let mut s = GuardSummary {
            tx: self.tx,
            ..Default::default()
        };
        let mut flag = vec![false; self.chi.len()];
        for (t, (chi, n)) in self.chi.iter().zip(&self.n).enumerate() {
            if n.iter().any(|c| *c < min_samples) {
                continue;
            }
            let measurable = self.detail.get(t).is_some_and(|d| *d >= GUARD_DETAIL);
            s.measurable += usize::from(measurable);
            s.tiles += 1;
            let (k, top) =
                chi.iter()
                    .copied()
                    .enumerate()
                    .fold(
                        (0, f32::NEG_INFINITY),
                        |a, (k, v)| if v > a.1 { (k, v) } else { a },
                    );
            if top > GUARD_CHI {
                s.disagree += 1;
                s.culprit[k] += 1;
            }
            if measurable && top > GUARD_CHI_DETAIL {
                s.disagree_measurable += 1;
                flag[t] = true;
            }
        }
        s.largest_cluster = largest_cluster(&flag, self.tx, self.ty);
        s
    }
}

/// The largest set of flagged cells of a `tx x ty` grid connected through
/// their eight neighbours.
fn largest_cluster(flag: &[bool], tx: usize, ty: usize) -> usize {
    let mut seen = vec![false; flag.len()];
    let mut best = 0;
    let mut stack = Vec::new();
    for start in 0..flag.len() {
        if !flag[start] || seen[start] {
            continue;
        }
        seen[start] = true;
        stack.push(start);
        let mut size = 0;
        while let Some(c) = stack.pop() {
            size += 1;
            let (x, y) = ((c % tx) as isize, (c / tx) as isize);
            for dy in -1..=1isize {
                for dx in -1..=1isize {
                    let (nx, ny) = (x + dx, y + dy);
                    if nx < 0 || ny < 0 || nx >= tx as isize || ny >= ty as isize {
                        continue;
                    }
                    let nc = ny as usize * tx + nx as usize;
                    if flag[nc] && !seen[nc] {
                        seen[nc] = true;
                        stack.push(nc);
                    }
                }
            }
        }
        best = best.max(size);
    }
    best
}

/// Rows of a member checked by [`guard`]: those whose index modulo
/// [`GUARD_EVERY`] is 0 or 1 (both green parities).
pub const GUARD_EVERY: usize = 16;

/// Each member's greens against the other three members' estimate of them
/// (the group's leave-one-out designs, [`GroupKernels::loo`]), per tile of
/// `tile` photosites of member 1's grid: `(v - estimate)^2` over the
/// injected model's variance of the difference, at the estimate's level.
/// A correctly placed member reads about 1 on detail and on flat ground; a
/// member that moved in part of the frame reads several times its siblings
/// there. Samples whose estimate or own value reads a clipped sample are
/// left out.
pub fn guard(m: &Members<'_>, grid: &KernelGrid, noise: &NoiseModel, tile: usize) -> Guard {
    let (w, h) = (m.views[0].active[2], m.views[0].active[3]);
    let (tx, ty) = (w.div_ceil(tile), h.div_ceil(tile));
    let reach = grid.reach() + 4;
    type Cell = ([f64; 4], [u32; 4], f64, u32);
    let d2 = f64::from(GUARD_DELTA * GUARD_DELTA);
    let rows: Vec<Vec<Cell>> = (0..ty)
        .into_par_iter()
        .map(|t| {
            let mut sums: Vec<Cell> = vec![([0f64; 4], [0u32; 4], 0f64, 0u32); tx];
            let (ya, yb) = (t * tile, ((t + 1) * tile).min(h));
            for qy in ya..yb {
                if qy % GUARD_EVERY > 1 {
                    continue;
                }
                let qy = qy as isize;
                if qy < reach || qy + reach >= h as isize {
                    continue;
                }
                // Green photosites of this row: x + y odd.
                let mut qx = (qy + 1).rem_euclid(2);
                while (qx as usize) < w {
                    let x = qx;
                    qx += 2;
                    if x < reach || x + reach >= w as isize {
                        continue;
                    }
                    let k = grid.at(x as usize, qy as usize);
                    let plane = CfaPlane::rggb_at(x as usize, qy as usize);
                    // The member's cell parity: (1, 0) or (0, 1).
                    let j = if x.rem_euclid(2) == 1 { 0 } else { 1 };
                    // The tile's detail: member 1's green gradient from the
                    // four diagonal greens around this one.
                    {
                        let (a, b, c, d) = (
                            m.at(0, x + 1, qy - 1),
                            m.at(0, x + 1, qy + 1),
                            m.at(0, x - 1, qy - 1),
                            m.at(0, x - 1, qy + 1),
                        );
                        if [a, b, c, d].iter().all(|v| *v < m.clip) {
                            let gx = f64::from(a + b - c - d) / 4.0;
                            let gy = f64::from(b + d - a - c) / 4.0;
                            let lvl = 0.25 * (a + b + c + d);
                            let var = f64::from(noise.variance(plane, lvl.max(0.0)).max(1e-6));
                            let cell = &mut sums[(x as usize / tile).min(tx - 1)];
                            cell.2 += (gx * gx + gy * gy) * d2 / var;
                            cell.3 += 1;
                        }
                    }
                    for mm in 0..4 {
                        let ap = &k.loo[mm][j];
                        if ap.taps.is_empty() {
                            continue;
                        }
                        // The design's anchor is the cell's site; this
                        // photosite is that site plus whole cells.
                        let own = m.at(mm, x, qy);
                        if !(own < m.clip) {
                            continue;
                        }
                        let mut est = 0f32;
                        let mut clipped = false;
                        for (&(km, dx, dy), &wt) in ap.taps.iter().zip(&ap.w) {
                            let v = m.at(km, x + dx, qy + dy);
                            clipped |= !(v < m.clip);
                            est += wt * v;
                        }
                        if clipped {
                            continue;
                        }
                        // Member mm's own sample, scaled to member 1's
                        // exposure as the estimate's taps are.
                        let inv_m = k.inv[mm];
                        let e = own * inv_m - est;
                        let var = noise.variance(plane, est.max(0.0))
                            * (inv_m * inv_m + ap.w.iter().map(|v| v * v).sum::<f32>());
                        let cell = &mut sums[(x as usize / tile).min(tx - 1)];
                        cell.0[mm] += f64::from(e * e / var.max(1e-6));
                        cell.1[mm] += 1;
                    }
                }
            }
            sums
        })
        .collect();
    let mut chi = Vec::with_capacity(tx * ty);
    let mut n = Vec::with_capacity(tx * ty);
    let mut detail = Vec::with_capacity(tx * ty);
    for row in rows {
        for (s, c, ds, dn) in row {
            detail.push(if dn > 0 {
                (ds / f64::from(dn)) as f32
            } else {
                f32::NAN
            });
            chi.push(std::array::from_fn(|k| {
                if c[k] > 0 {
                    (s[k] / f64::from(c[k])) as f32
                } else {
                    f32::NAN
                }
            }));
            n.push(c);
        }
    }
    Guard {
        tile,
        tx,
        ty,
        chi,
        n,
        detail,
    }
}

#[cfg(test)]
#[path = "exact-assembly-tests.rs"]
mod tests;

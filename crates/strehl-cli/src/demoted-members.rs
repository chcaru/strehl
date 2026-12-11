//! Survey item Q26, first step: a demoted four-shot group keeps its light.
//!
//! A group the gate refuses (`pixel_shift_cmd::demotion`) is folded as its
//! member 1 alone, and members 2-4 are not even decoded: three quarters of
//! the plane's light is lost. Under `STREHL_DEMOTED_MEMBERS=fold` each member
//! the group measurement placed (`GroupCheck`: integer offset, sub-photosite
//! residual, exposure gain) is read where it was measured and combined into
//! member 1's mosaic before the gather, as single-shot light: at every site of
//! member 1, of colour `c`, member `k`'s Malvar estimate of `c` at
//! `x + o_k + r_k` (bilinear between its photosites), divided by its exposure
//! gain. No colour is assembled: every site keeps member 1's colour.
//!
//! The fold then gathers the combined mosaic through the plane's own warp, so
//! member `k` is placed at the warp composed with its measured offset and
//! residual. The route keeps the fold's one-frame-per-plane structure (the
//! warp map, the depth index, the half-stacks, the GPU fold) untouched; the
//! price is that members 2-4 are interpolated twice (here, then by the
//! gather), where four frames folded separately would be interpolated once.
//!
//! Why a gate: a group is demoted mostly because its members disagree in
//! places (motion between exposures, a slip). A plain mean would ghost there.
//! Each member's estimate is admitted at a site only when it lies within
//! [`GATE_SIGMA`] noise sigmas of member 1's sample (the injected model's
//! temporal variance at member 1's signal, for the difference of two
//! samples). Where members disagree the site keeps member 1's value, which is
//! what the default folds; where they agree it is the mean of those admitted.
//! The gate also refuses a member's estimate on fine detail its interpolation
//! cannot follow, so the gain is light on smooth and moderately detailed
//! ground, and nothing is taken from member 1's own sharpest sites.
//!
//! `STREHL_DEMOTED_MEMBERS=negate` is the placebo: the residuals applied
//! reversed, misplacing each member by twice its residual.
//!
//! Default off: nothing here runs, and a demoted group is folded as before.
//! The longer-term direction is N11 (one merge on measured positions for any
//! burst); see `experiments/q26-demoted-members-2026-11-28/README.md`.
// `!(x < limit)` is deliberate throughout: it also rejects NaN.
#![allow(clippy::neg_cmp_op_on_partial_ord)]
use anyhow::{Context, Result};
use rayon::prelude::*;
use strehl_core::CfaPlane;
use strehl_core::demosaic::{MosaicRows, demosaic_malvar_rows_planar};
use strehl_core::pixel_shift::{CLIP_FRACTION, cfa_colour};

use crate::pixel_shift_cmd::GroupCheck;

/// The switch.
pub const ENV: &str = "STREHL_DEMOTED_MEMBERS";

/// What a demoted group contributes.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Mode {
    /// Member 1 alone (the default).
    Off,
    /// Every placed member, at its measured offset plus residual.
    Fold,
    /// Placebo: the residuals applied reversed.
    Negate,
}

impl Mode {
    /// Unset, empty, `0` or `off`: [`Mode::Off`]; `fold`; `negate`.
    pub fn parse(value: Option<&str>) -> Result<Self> {
        match value.map(str::trim) {
            None | Some("") | Some("0") | Some("off") => Ok(Self::Off),
            Some("fold") => Ok(Self::Fold),
            Some("negate") => Ok(Self::Negate),
            Some(other) => anyhow::bail!("{ENV}: expected off, fold or negate, got {other:?}"),
        }
    }

    pub fn from_env() -> Result<Self> {
        match std::env::var(ENV) {
            Err(std::env::VarError::NotPresent) => Ok(Self::Off),
            Err(e) => Err(e).context(ENV),
            Ok(v) => Self::parse(Some(&v)),
        }
    }

    pub fn folds(self) -> bool {
        self != Self::Off
    }
}

/// A member's estimate is admitted within this many sigmas of the noise of
/// the difference between two samples at member 1's signal.
pub const GATE_SIGMA: f32 = 4.0;

/// A member whose fit's structure factor is at or under this was not
/// measured (`pixel_shift_cmd::demotion`'s `measurable` test) and is not
/// placed.
const MEASURED: f64 = 0.8;

/// Output rows per parallel band.
const BAND: usize = 32;

/// Where one of members 2-4 is read, in photosites of member 1's active
/// coordinates, and its exposure relative to member 1.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Placed {
    /// Member `k`'s photosite `x + shift` sees what member 1's `x` sees.
    pub shift: [f64; 2],
    /// Member flux over member 1's.
    pub gain: f64,
}

/// Members 2-4's placements from the group measurement, `None` for a member
/// that cannot be placed: its fit found no structure, its residual or gain
/// is not finite, or its buffer, active area or levels differ from member 1's.
pub fn placements(
    check: &GroupCheck,
    first: &strehl_raw::Frame,
    members: &[strehl_raw::Frame; 3],
    mode: Mode,
) -> [Option<Placed>; 3] {
    let sign = if mode == Mode::Negate { -1.0 } else { 1.0 };
    std::array::from_fn(|i| {
        let k = i + 1;
        let m = &members[i];
        let r = check.residual[k];
        let o = check.offsets[k];
        let g = check.gains[k];
        let same = m.stride == first.stride
            && m.buffer_height == first.buffer_height
            && m.active == first.active
            && m.levels == first.levels;
        (check.precision[k] > MEASURED
            && r.iter().all(|v| v.is_finite())
            && g.is_finite()
            && g > 0.0
            && same)
            .then(|| Placed {
                shift: [o.0 as f64 + sign * r[0], o.1 as f64 + sign * r[1]],
                gain: g,
            })
    })
}

/// What the fold of one group did.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Folded {
    /// Members placed (0-3).
    pub placed: usize,
    /// Member 1's active sites, and those under clipping (kept as they are).
    pub sites: u64,
    pub clipped: u64,
    /// Per member: sites where it had an estimate (inside its buffer,
    /// unclipped), and where the gate admitted it.
    pub reached: [u64; 3],
    pub admitted: [u64; 3],
}

impl Folded {
    fn add(&mut self, o: &Folded) {
        self.sites += o.sites;
        self.clipped += o.clipped;
        for k in 0..3 {
            self.reached[k] += o.reached[k];
            self.admitted[k] += o.admitted[k];
        }
    }

    /// Mean number of samples per active site (1 to 4).
    pub fn samples_per_site(&self) -> f64 {
        (self.sites + self.admitted.iter().sum::<u64>()) as f64 / self.sites.max(1) as f64
    }
}

/// Combine members 2-4 into `first`'s mosaic where `placed` puts them
/// ([`placements`]); every sample outside the active area is left alone.
pub fn fold_into(
    first: &mut strehl_raw::Frame,
    members: &[strehl_raw::Frame; 3],
    placed: &[Option<Placed>; 3],
    noise: &strehl_core::noise::NoiseModel,
) -> Folded {
    fold_with(first, members, placed, noise, GATE_SIGMA)
}

/// One member's Malvar channels over a window of active rows.
struct Channels {
    /// First active row held.
    lo: usize,
    rgb: [Vec<f32>; 3],
}

/// Member `m`'s white-balanced Malvar channels over active rows `lo..=hi`.
fn channels(m: &strehl_raw::Frame, lo: usize, hi: usize) -> Channels {
    let (w, h) = (m.active.width, m.active.height);
    let (ax, ay, stride) = (m.active.x, m.active.y, m.stride);
    let black = m.levels.black;
    let wb = crate::align_cmd::wb_gains(&m.wb_coeffs);
    let (wlo, whi) = MosaicRows::span(h, lo, hi);
    let mut window = vec![0f32; (whi - wlo + 1) * w];
    for (r, row) in window.chunks_mut(w).enumerate() {
        let y = wlo + r;
        let src = &m.data[(ay + y) * stride + ax..(ay + y) * stride + ax + w];
        for (x, (o, s)) in row.iter_mut().zip(src).enumerate() {
            *o = (f32::from(*s) - black) * wb[cfa_colour(x as isize, y as isize)];
        }
    }
    let mosaic = MosaicRows {
        data: &window,
        width: w,
        height: h,
        first: wlo,
    };
    let n = (hi - lo + 1) * w;
    let mut rgb = [vec![0f32; n], vec![0f32; n], vec![0f32; n]];
    {
        let [r, g, b] = &mut rgb;
        for (i, ((rr, gg), bb)) in r
            .chunks_mut(w)
            .zip(g.chunks_mut(w))
            .zip(b.chunks_mut(w))
            .enumerate()
        {
            demosaic_malvar_rows_planar(&mosaic, lo + i, rr, gg, bb);
        }
    }
    Channels { lo, rgb }
}

/// A placed member as the fold reads it: its index, the integer part and
/// fraction of its shift, its white balance and inverse exposure gain.
type Use = (usize, [isize; 2], [f32; 2], [f32; 3], f32);

fn fold_with(
    first: &mut strehl_raw::Frame,
    members: &[strehl_raw::Frame; 3],
    placed: &[Option<Placed>; 3],
    noise: &strehl_core::noise::NoiseModel,
    sigma: f32,
) -> Folded {
    let (w, h) = (first.active.width, first.active.height);
    let (ax, ay, stride) = (first.active.x, first.active.y, first.stride);
    let black = first.levels.black;
    let clip = CLIP_FRACTION * (first.levels.white - black);
    // Each placed member: index, integer part and fraction of its shift,
    // its white balance and inverse exposure gain.
    let used: Vec<Use> = placed
        .iter()
        .enumerate()
        .filter_map(|(k, p)| {
            let p = (*p)?;
            let i = [p.shift[0].floor(), p.shift[1].floor()];
            Some((
                k,
                [i[0] as isize, i[1] as isize],
                [(p.shift[0] - i[0]) as f32, (p.shift[1] - i[1]) as f32],
                crate::align_cmd::wb_gains(&members[k].wb_coeffs),
                (1.0 / p.gain) as f32,
            ))
        })
        .collect();
    let mut total = Folded {
        placed: used.len(),
        ..Default::default()
    };
    if w == 0 || h == 0 {
        return total;
    }
    let rows = &mut first.data[ay * stride..(ay + h) * stride];
    let bands: Vec<Folded> = rows
        .par_chunks_mut(BAND * stride)
        .enumerate()
        .map(|(b, chunk)| {
            let y0 = b * BAND;
            let y1 = (y0 + BAND).min(h);
            let mut stats = Folded::default();
            // Each member's channels over the rows this band reads.
            let held: Vec<Channels> = used
                .iter()
                .map(|&(k, i, _, _, _)| {
                    let at = |y: isize| y.clamp(0, h as isize - 1) as usize;
                    channels(
                        &members[k],
                        at(y0 as isize + i[1]),
                        at(y1 as isize - 1 + i[1] + 1),
                    )
                })
                .collect();
            for y in y0..y1 {
                let row = &mut chunk[(y - y0) * stride + ax..(y - y0) * stride + ax + w];
                for (x, s) in row.iter_mut().enumerate() {
                    stats.sites += 1;
                    let v1 = f32::from(*s) - black;
                    if !(v1 < clip) {
                        stats.clipped += 1;
                        continue;
                    }
                    let c = cfa_colour(x as isize, y as isize);
                    let site = CfaPlane::rggb_at(x, y);
                    let var = noise.variance(site, v1);
                    let filled = noise.filled_sites().is_some();
                    // P6 (`STREHL_FILLED_SITES=noise`): this site's own
                    // variance; the other member's (taken per member below)
                    // at its nearest site. Without a map: 2 var, as before.
                    let var1 = if filled {
                        noise.variance_at(site, x, y, v1)
                    } else {
                        var
                    };
                    let tol = sigma * (2.0 * var).sqrt();
                    let (mut acc, mut n) = (v1, 1u32);
                    for (u, &(k, i, f, wb, inv)) in used.iter().enumerate() {
                        let (px, py) = (x as isize + i[0], y as isize + i[1]);
                        if px < 0 || py < 0 || px + 1 >= w as isize || py + 1 >= h as isize {
                            continue;
                        }
                        let ch = &held[u];
                        let plane = &ch.rgb[c];
                        let at =
                            |xx: isize, yy: isize| plane[(yy as usize - ch.lo) * w + xx as usize];
                        let top = at(px, py) * (1.0 - f[0]) + at(px + 1, py) * f[0];
                        let bottom = at(px, py + 1) * (1.0 - f[0]) + at(px + 1, py + 1) * f[0];
                        let e = (top * (1.0 - f[1]) + bottom * f[1]) / wb[c] * inv;
                        if !(e < clip) {
                            continue;
                        }
                        stats.reached[k] += 1;
                        let tol = if filled {
                            let (nx, ny) = (
                                (px + isize::from(f[0] >= 0.5)) as usize,
                                (py + isize::from(f[1] >= 0.5)) as usize,
                            );
                            sigma * (var1 + noise.variance_at(site, nx, ny, v1)).sqrt()
                        } else {
                            tol
                        };
                        if (e - v1).abs() <= tol {
                            stats.admitted[k] += 1;
                            acc += e;
                            n += 1;
                        }
                    }
                    if n > 1 {
                        *s = (black + acc / n as f32).round().clamp(0.0, u16::MAX as f32) as u16;
                    }
                }
            }
            stats
        })
        .collect();
    for b in &bands {
        total.add(b);
    }
    total
}

/// The line a render prints for one folded group.
pub fn report(index: usize, placed: &[Option<Placed>; 3], f: &Folded) -> String {
    let members: Vec<String> = placed
        .iter()
        .enumerate()
        .map(|(i, p)| match p {
            Some(p) => format!(
                "m{} at ({:+.2}, {:+.2}) admitted {:.1} %",
                i + 2,
                p.shift[0],
                p.shift[1],
                100.0 * f.admitted[i] as f64 / f.sites.max(1) as f64
            ),
            None => format!("m{} not placed", i + 2),
        })
        .collect();
    format!(
        "pixel shift     : frame {index} demoted; its members folded as single-shot light ({ENV}): {}; {:.2} samples a site",
        members.join(", "),
        f.samples_per_site()
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::pixel_shift_cmd::tests::synthetic_noise;

    const BLACK: f32 = 512.0;
    const WHITE: f32 = 15360.0;
    const WB: [f32; 4] = [2.0, 1.0, 1.5, f32::NAN];

    /// A smooth scene with a few edges, per colour, at real coordinates.
    fn scene(c: usize, x: f64, y: f64) -> f64 {
        let base = 1500.0 + 600.0 * (x * 0.05).sin() * (y * 0.037).cos();
        let edge = if (x - 0.7 * y).rem_euclid(97.0) < 40.0 {
            500.0
        } else {
            0.0
        };
        [0.6, 1.0, 0.75][c] * (base + edge)
    }

    /// SplitMix64 normals (Box-Muller), the same on every platform.
    struct Normals(u64);
    impl Normals {
        fn next_u(&mut self) -> f64 {
            self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
            let mut z = self.0;
            z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
            z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
            ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
        }
        fn next(&mut self) -> f64 {
            let u1 = self.next_u().max(1e-300);
            let u2 = self.next_u();
            (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos()
        }
    }

    /// One member: photosite `q` sees `truth(q - shift)`, where `moved`
    /// says which sites see the scene displaced by a further `(dx, dy)`
    /// (local motion). With `noisy`, photon and read noise from the injected
    /// model; `noise-free` frames are the truth the fold is scored against.
    fn member(
        shift: [f64; 2],
        seed: u64,
        noisy: bool,
        moved: Option<([usize; 4], [f64; 2])>,
        truth: &dyn Fn(usize, f64, f64) -> f64,
    ) -> strehl_raw::Frame {
        let (aw, ah, ox, oy) = (160usize, 128usize, 6usize, 4usize);
        let (stride, bh) = (aw + 2 * ox, ah + 2 * oy);
        let model = synthetic_noise();
        let mut rng = Normals(seed);
        let mut data = vec![0u16; stride * bh];
        for by in 0..bh {
            for bx in 0..stride {
                let (x, y) = (bx as isize - ox as isize, by as isize - oy as isize);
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
                let s = truth(c, sx, sy);
                let plane = CfaPlane::rggb_at(x.rem_euclid(2) as usize, y.rem_euclid(2) as usize);
                let n = if noisy {
                    rng.next() * f64::from(model.sigma(plane, s as f32))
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
                x: ox,
                y: oy,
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
            path: std::path::PathBuf::from(format!("q26-synthetic-{seed}")),
        }
    }

    const OFFSETS: [(isize, isize); 4] = [(0, 0), (1, 0), (1, 1), (0, 1)];
    const RESIDUALS: [[f64; 2]; 4] = [[0.0, 0.0], [0.23, -0.12], [-0.31, 0.18], [0.08, 0.27]];

    fn shift(k: usize) -> [f64; 2] {
        [
            OFFSETS[k].0 as f64 + RESIDUALS[k][0],
            OFFSETS[k].1 as f64 + RESIDUALS[k][1],
        ]
    }

    fn check() -> GroupCheck {
        GroupCheck {
            offsets: OFFSETS,
            precision: [1.0; 4],
            residual: RESIDUALS,
            gains: [1.0; 4],
            parities: true,
        }
    }

    fn group(
        moved: Option<([usize; 4], [f64; 2])>,
    ) -> (strehl_raw::Frame, [strehl_raw::Frame; 3], strehl_raw::Frame) {
        let first = member([0.0; 2], 1, true, None, &scene);
        let members = [1, 2, 3].map(|k| {
            let m = if k == 2 { moved } else { None };
            member(shift(k), 10 + k as u64, true, m, &scene)
        });
        let truth = member([0.0; 2], 0, false, None, &scene);
        (first, members, truth)
    }

    /// Mean square error against the truth over active sites at least
    /// `inset` from the edge, and inside `only` when given.
    fn mse(
        f: &strehl_raw::Frame,
        truth: &strehl_raw::Frame,
        inset: usize,
        only: Option<[usize; 4]>,
    ) -> f64 {
        let a = f.active;
        let mut sum = 0.0;
        let mut n = 0usize;
        for y in inset..a.height - inset {
            for x in inset..a.width - inset {
                if let Some(r) = only
                    && !(x >= r[0] && x < r[0] + r[2] && y >= r[1] && y < r[1] + r[3])
                {
                    continue;
                }
                let i = (a.y + y) * f.stride + a.x + x;
                let d = f64::from(f.data[i]) - f64::from(truth.data[i]);
                sum += d * d;
                n += 1;
            }
        }
        sum / n as f64
    }

    #[test]
    fn the_switch_parses_and_defaults_off() {
        assert_eq!(Mode::parse(None).unwrap(), Mode::Off);
        for v in ["", " ", "0", "off"] {
            assert_eq!(Mode::parse(Some(v)).unwrap(), Mode::Off, "{v:?}");
        }
        assert_eq!(Mode::parse(Some("fold")).unwrap(), Mode::Fold);
        assert_eq!(Mode::parse(Some(" negate ")).unwrap(), Mode::Negate);
        assert!(!Mode::Off.folds() && Mode::Fold.folds() && Mode::Negate.folds());
        let e = Mode::parse(Some("on")).unwrap_err().to_string();
        assert!(e.contains(ENV) && e.contains("\"on\""), "{e}");
    }

    /// The fixture's convention is the measurement's: `check_group` on the
    /// planted members reads back the planted offsets and residuals.
    #[test]
    fn the_planted_members_measure_where_they_were_put() {
        // Noise-free and textured both ways, so the fit reads the plant
        // itself (the smooth scene's weak vertical structure reads its own
        // noise there).
        let busy = |c: usize, x: f64, y: f64| {
            scene(c, x, y) + [0.6, 1.0, 0.75][c] * 700.0 * ((x * 0.21).sin() * (y * 0.17).sin())
        };
        let first = member([0.0; 2], 1, false, None, &busy);
        let members = [1, 2, 3].map(|k| member(shift(k), 10 + k as u64, false, None, &busy));
        let frames = [&first, &members[0], &members[1], &members[2]];
        let m = crate::pixel_shift_cmd::measure(frames, &synthetic_noise());
        assert_eq!(m.check.offsets, OFFSETS);
        for (k, (got, want)) in m.check.residual.iter().zip(RESIDUALS).enumerate().skip(1) {
            for (a, (g, w)) in got.iter().zip(want).enumerate() {
                assert!(
                    (g - w).abs() < 0.08,
                    "member {k} axis {a}: measured {got:?}, planted {want:?}"
                );
            }
        }
    }

    /// The light: on a still group placed at its measured positions, the
    /// folded mosaic's error against the truth falls well below member 1's
    /// own (four samples a site would give a quarter; the interpolation
    /// correlates and smooths), with nearly every site admitting all three.
    #[test]
    fn a_still_group_keeps_its_light() {
        let (mut first, members, truth) = group(None);
        let before = mse(&first, &truth, 4, None);
        let placed = placements(&check(), &first, &members, Mode::Fold);
        assert!(placed.iter().all(Option::is_some));
        let f = fold_into(&mut first, &members, &placed, &synthetic_noise());
        let after = mse(&first, &truth, 4, None);
        eprintln!(
            "still group: mse {before:.1} -> {after:.1}, {:.3} samples a site",
            f.samples_per_site()
        );
        assert!(after < 0.45 * before, "mse {before:.1} -> {after:.1}");
        assert!(f.samples_per_site() > 3.8, "{f:?}");
        assert_eq!(f.placed, 3);
    }

    /// The failing input: one member displaced by 3 photosites over a
    /// textured patch (local motion, what demotes most groups). Ungated, the
    /// mean ghosts there and its error rises far above member 1's own; the
    /// gate keeps the patch near member 1's error while the rest of the frame
    /// still gains.
    #[test]
    fn a_member_that_moved_in_places_is_refused_there() {
        let patch = [40usize, 30, 60, 50];
        let moved = Some((patch, [3.0, 0.0]));
        let busy = |c: usize, x: f64, y: f64| {
            scene(c, x, y) + [0.6, 1.0, 0.75][c] * 900.0 * ((x * 0.45).sin() * (y * 0.31).sin())
        };
        let first = member([0.0; 2], 1, true, None, &busy);
        let members = [1, 2, 3].map(|k| {
            let m = if k == 2 { moved } else { None };
            member(shift(k), 10 + k as u64, true, m, &busy)
        });
        let truth = member([0.0; 2], 0, false, None, &busy);
        let own = mse(&first, &truth, 4, Some(patch));
        let placed = placements(&check(), &first, &members, Mode::Fold);
        let noise = synthetic_noise();

        let mut plain = first.clone();
        fold_with(&mut plain, &members, &placed, &noise, f32::INFINITY);
        let ghost = mse(&plain, &truth, 4, Some(patch));
        assert!(
            ghost > 4.0 * own,
            "the input must make a plain mean fail: {own:.1} -> {ghost:.1}"
        );

        let mut gated = first.clone();
        let f = fold_into(&mut gated, &members, &placed, &noise);
        let kept = mse(&gated, &truth, 4, Some(patch));
        eprintln!(
            "moved patch: member 1 {own:.1}, ungated {ghost:.1}, gated {kept:.1}; admitted {:?} of {}",
            f.admitted, f.sites
        );
        assert!(
            kept < 1.5 * own,
            "gated patch error {own:.1} -> {kept:.1} (ungated {ghost:.1})"
        );
        // The moved member is refused far more often than the others.
        assert!(
            f.admitted[1] < f.admitted[0] && f.admitted[1] < f.admitted[2],
            "{f:?}"
        );
    }

    /// Placement matters: with the residuals applied reversed (the placebo)
    /// the members land up to 0.6 photosite off; on detailed ground the gate
    /// admits fewer of them and the error rises against the measured arm.
    #[test]
    fn the_reversed_residual_placebo_does_worse() {
        let busy = |c: usize, x: f64, y: f64| {
            scene(c, x, y) + [0.6, 1.0, 0.75][c] * 700.0 * ((x * 0.6).sin() * (y * 0.5).sin())
        };
        let first = member([0.0; 2], 1, true, None, &busy);
        let members = [1, 2, 3].map(|k| member(shift(k), 10 + k as u64, true, None, &busy));
        let truth = member([0.0; 2], 0, false, None, &busy);
        let noise = synthetic_noise();
        let mut right = first.clone();
        let fr = fold_into(
            &mut right,
            &members,
            &placements(&check(), &first, &members, Mode::Fold),
            &noise,
        );
        let mut wrong = first.clone();
        let fw = fold_into(
            &mut wrong,
            &members,
            &placements(&check(), &first, &members, Mode::Negate),
            &noise,
        );
        let (er, ew) = (mse(&right, &truth, 4, None), mse(&wrong, &truth, 4, None));
        eprintln!(
            "placebo: measured {er:.1} ({:.3} a site), reversed {ew:.1} ({:.3} a site), member 1 {:.1}",
            fr.samples_per_site(),
            fw.samples_per_site(),
            mse(&first, &truth, 4, None)
        );
        assert!(ew > 1.2 * er, "measured {er:.1}, reversed {ew:.1}");
        assert!(
            fw.samples_per_site() < fr.samples_per_site(),
            "{fr:?} {fw:?}"
        );
    }

    /// A member that cannot be placed contributes nothing, and with none
    /// placed member 1 comes back sample for sample: an unmeasured fit,
    /// a NaN residual, other levels, another active area.
    #[test]
    fn members_that_cannot_be_placed_change_nothing() {
        let (first, mut members, _) = group(None);
        let mut c = check();
        c.precision[1] = 0.5;
        c.residual[2] = [f64::NAN, 0.0];
        members[2].levels.black = 500.0;
        let placed = placements(&c, &first, &members, Mode::Fold);
        assert_eq!(placed, [None, None, None]);
        let mut folded = first.clone();
        let f = fold_into(&mut folded, &members, &placed, &synthetic_noise());
        assert!(
            folded.data == first.data,
            "a fold with nothing placed changed the mosaic"
        );
        assert_eq!(f.placed, 0);
        assert_eq!(f.admitted, [0; 3]);
        let mut other = members.clone();
        other[0].active.width -= 2;
        assert!(placements(&check(), &first, &other, Mode::Fold)[0].is_none());
    }

    /// Clipped sites of member 1 are kept, and the margin outside the active
    /// area is never written.
    #[test]
    fn clipped_sites_and_the_margin_are_left_alone() {
        let bright = |c: usize, x: f64, y: f64| {
            if x > 80.0 { 20000.0 } else { scene(c, x, y) }
        };
        let first = member([0.0; 2], 1, true, None, &bright);
        let members = [1, 2, 3].map(|k| member(shift(k), 10 + k as u64, true, None, &bright));
        let mut folded = first.clone();
        let f = fold_into(
            &mut folded,
            &members,
            &placements(&check(), &first, &members, Mode::Fold),
            &synthetic_noise(),
        );
        assert!(f.clipped > 0);
        let a = first.active;
        for by in 0..first.buffer_height {
            for bx in 0..first.stride {
                let i = by * first.stride + bx;
                let inside = bx >= a.x && bx < a.x + a.width && by >= a.y && by < a.y + a.height;
                let clipped = f32::from(first.data[i]) - BLACK >= CLIP_FRACTION * (WHITE - BLACK);
                if !inside || clipped {
                    assert_eq!(folded.data[i], first.data[i], "({bx}, {by})");
                }
            }
        }
        assert!(
            folded.data != first.data,
            "the unclipped part should change"
        );
    }

    /// The exposure gain is divided out: a member at 1.25x member 1's flux
    /// folds as well as one at the same flux.
    #[test]
    fn a_brighter_member_is_scaled_to_member_1() {
        let (first, mut members, truth) = group(None);
        let bright = |c: usize, x: f64, y: f64| 1.25 * scene(c, x, y);
        members[1] = member(shift(2), 12, true, None, &bright);
        let mut c = check();
        c.gains[2] = 1.25;
        let mut folded = first.clone();
        let f = fold_into(
            &mut folded,
            &members,
            &placements(&c, &first, &members, Mode::Fold),
            &synthetic_noise(),
        );
        assert!(mse(&folded, &truth, 4, None) < 0.45 * mse(&first, &truth, 4, None));
        assert!(f.admitted[1] as f64 > 0.9 * f.admitted[0] as f64, "{f:?}");
    }
}

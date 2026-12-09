//! The ground key (specular-subject plan GT1, [`ENV`]`=key`): the
//! photograph's background develops exactly black.
//!
//! The key is measured on the picture, not on the subject outline. On the
//! green scarab of 2026-12-04 the capture's outline leaves out claws and
//! setae, and on the wing of 2026-11-28 it is a region of interest drawn
//! across the wing, so a matte grown from either would delete subject
//! (VERIFIED by overlay; record in
//! `experiments/green-scarab-quality-2026-12-04/`).
//!
//! Per quad: the developed luminance less the background's median
//! ([`super::tone_subject::measure_ground_region`]), blurred (sigma
//! [`SIGMA`] quads), then its maximum over a disc of radius [`RADIUS`]
//! quads, so a seta one quad wide keeps the light of its brightest
//! neighbourhood. The threshold is the background region's [`KEY_PCT`]th
//! percentile of that key, [`MARGIN_STOPS`] up; membership falls from 1 at
//! the threshold to 0 [`SOFT_STOPS`] above it (a smoothstep in log2). The
//! photograph's encoded samples are multiplied by one minus the membership,
//! sampled bilinearly at each pixel, so the ground is exactly 0. The linear
//! master is not touched: the key is a rendering decision.

use anyhow::{Context, Result};
use rayon::prelude::*;

use super::tone_subject::{GROUND_BLOCK, measure_ground_region};

/// Unset, empty, `key` or `on` (the default since 2026-12-04): a dark ground
/// is keyed to black on a toned render. `off`: no key (the photograph is
/// byte for byte what it was before the key). Anything else is an error.
pub(crate) const ENV: &str = "STREHL_TONE_GROUND";
/// Blur of the key's light, quads.
const SIGMA: f32 = 1.5;
/// Radius of the disc the key takes its maximum over, quads.
const RADIUS: usize = 4;
/// The background region's percentile of the key the threshold starts from.
const KEY_PCT: f64 = 99.9;
/// The threshold sits this many stops over that percentile.
const MARGIN_STOPS: f32 = 1.0;
/// Width of the feather above the threshold, stops.
const SOFT_STOPS: f32 = 1.0;
/// The key is for a dark ground: the background region's median developed
/// luminance is at most this (7 stops under display white). The green
/// scarab's black velvet reads 0.00048 and the wing's 0.00089; a grey card
/// reads about 0.18. On a light ground the frame's darkest flat region can
/// be inside the subject, which the key would delete.
const DARK_GROUND: f32 = 1.0 / 128.0;
/// The background region covers at least this share of the frame (the
/// scarab's covers 39.9 %, the wing's 25.5 %). A smaller dark flat region
/// is as likely a shadow inside a subject that fills the frame.
const MIN_SHARE: f64 = 0.10;

/// [`ENV`] parsed.
pub(crate) fn enabled() -> Result<bool> {
    match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => Ok(true),
        Err(e) => Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "off" => Ok(false),
            "" | "key" | "on" => Ok(true),
            other => anyhow::bail!("{ENV}={other}: expected `key` or `off`"),
        },
    }
}

/// Ground membership per quad: 1 is ground (developed black), 0 subject.
pub(crate) struct Key {
    qw: usize,
    qh: usize,
    member: Vec<f32>,
}

/// Membership of a key value against the threshold `thr`.
fn membership(k: f32, thr: f32) -> f32 {
    if k.is_nan() || k <= thr {
        return 1.0;
    }
    let t = ((k / thr).log2() / SOFT_STOPS).clamp(0.0, 1.0);
    1.0 - t * t * (3.0 - 2.0 * t)
}

/// Separable Gaussian blur of a `w x h` plane, borders clamped.
fn blur(v: &mut [f32], w: usize, h: usize, sigma: f32) {
    let r = (3.0 * sigma).ceil() as isize;
    let k: Vec<f32> = (-r..=r)
        .map(|d| (-0.5 * (d * d) as f32 / (sigma * sigma)).exp())
        .collect();
    let sum: f32 = k.iter().sum();
    let k: Vec<f32> = k.iter().map(|x| x / sum).collect();
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let src = &v[y * w..(y + 1) * w];
        for (x, o) in row.iter_mut().enumerate() {
            let mut acc = 0f32;
            for (j, kk) in k.iter().enumerate() {
                let xx = (x as isize + j as isize - r).clamp(0, w as isize - 1) as usize;
                acc += kk * src[xx];
            }
            *o = acc;
        }
    });
    v.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            let mut acc = 0f32;
            for (j, kk) in k.iter().enumerate() {
                let yy = (y as isize + j as isize - r).clamp(0, h as isize - 1) as usize;
                acc += kk * tmp[yy * w + x];
            }
            *o = acc;
        }
    });
}

/// The maximum of `v` over a disc of radius `r` around each sample.
fn disc_max(v: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    let half: Vec<usize> = (0..=r)
        .map(|d| (((r * r - d * d) as f64).sqrt()).floor() as usize)
        .collect();
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for (x, o) in row.iter_mut().enumerate() {
            let mut m = f32::NEG_INFINITY;
            for yy in y.saturating_sub(r)..(y + r + 1).min(h) {
                let hw = half[yy.abs_diff(y)];
                let line = &v[yy * w..(yy + 1) * w];
                for &s in &line[x.saturating_sub(hw)..(x + hw + 1).min(w)] {
                    m = m.max(s);
                }
            }
            *o = m;
        }
    });
    out
}

fn percentile(v: &mut [f32], pct: f64) -> f32 {
    let k = (((pct / 100.0) * (v.len() - 1) as f64).round() as usize).min(v.len() - 1);
    *v.select_nth_unstable_by(k, f32::total_cmp).1
}

impl Key {
    /// Measure the key on a `qw x qh` quad grid; `lum(x, y)` is quad
    /// `(x, y)`'s developed linear luminance. `Err` says why there is none.
    pub(crate) fn measure(
        qw: usize,
        qh: usize,
        lum: impl Fn(usize, usize) -> f32 + Sync,
    ) -> std::result::Result<Key, String> {
        let (ground, region) = measure_ground_region(qw, qh, &lum)?;
        if ground.median.is_nan() || ground.median > DARK_GROUND {
            return Err(format!(
                "the background's median luminance {:.5} is over {DARK_GROUND:.5}: not a dark ground",
                ground.median
            ));
        }
        // The robust region (STREHL_GROUND_REGION=robust) is the union of
        // the ground's pockets and has its own floor.
        let min_share = if strehl_edit::finish_switches::ground_region_robust() {
            strehl_edit::ROBUST_MIN_SHARE
        } else {
            MIN_SHARE
        };
        if ground.share < min_share {
            return Err(format!(
                "the background covers {:.1} % of the frame, under {:.0} %",
                100.0 * ground.share,
                100.0 * min_share
            ));
        }
        let bw = qw / GROUND_BLOCK;
        let bh = qh / GROUND_BLOCK;
        let mut light: Vec<f32> = (0..qw * qh)
            .into_par_iter()
            .map(|i| {
                let l = lum(i % qw, i / qw) - ground.median;
                if l.is_finite() { l.max(0.0) } else { 0.0 }
            })
            .collect();
        blur(&mut light, qw, qh, SIGMA);
        let key = disc_max(&light, qw, qh, RADIUS);
        // The threshold reads background blocks whose eight neighbours are
        // background too: the blur and the disc carry subject light up to
        // REACH quads into the blocks beside it, and on a small subject those
        // quads alone would set the percentile (a block, 16 quads, is wider).
        const _: () = assert!(GROUND_BLOCK > RADIUS + 3 * SIGMA as usize + 1);
        let inner: Vec<bool> = (0..bw * bh)
            .map(|b| {
                let (bx, by) = ((b % bw) as isize, (b / bw) as isize);
                (-1..=1).all(|dy| {
                    (-1..=1).all(|dx| {
                        let (x, y) = (bx + dx, by + dy);
                        x < 0
                            || y < 0
                            || x >= bw as isize
                            || y >= bh as isize
                            || region[y as usize * bw + x as usize]
                    })
                })
            })
            .collect();
        let mut in_ground: Vec<f32> = (0..qw * qh)
            .into_par_iter()
            .filter(|&i| {
                let (bx, by) = (i % qw / GROUND_BLOCK, i / qw / GROUND_BLOCK);
                bx < bw && by < bh && region[by * bw + bx] && inner[by * bw + bx]
            })
            .map(|i| key[i])
            .collect();
        if in_ground.is_empty() {
            return Err("the background region has no block inside it".into());
        }
        let p = percentile(&mut in_ground, KEY_PCT);
        if p.is_nan() || p <= 0.0 {
            return Err(format!(
                "the background's p{KEY_PCT} key is {p:.3e}: nothing over its median to key on"
            ));
        }
        let thr = p * MARGIN_STOPS.exp2();
        let member: Vec<f32> = key.par_iter().map(|&k| membership(k, thr)).collect();
        let full = member.iter().filter(|&&m| m >= 1.0).count();
        let feather = member.iter().filter(|&&m| m > 0.0 && m < 1.0).count();
        let n = (qw * qh) as f64;
        eprintln!(
            "tone ground key : background {:.1} % of the frame, median luminance {:.6}; key = luminance \
             over that, blurred sigma {SIGMA} quads, maximum over a disc of {RADIUS} quads; \
             threshold {thr:.6} (the background's p{KEY_PCT} {p:.6}, +{MARGIN_STOPS} stop), feather \
             {SOFT_STOPS} stop; {:.1} % of the frame developed black, {:.2} % feathered ({ENV}=key)",
            100.0 * ground.share,
            ground.median,
            100.0 * full as f64 / n,
            100.0 * feather as f64 / n,
        );
        Ok(Key { qw, qh, member })
    }

    /// Membership at full-resolution pixel `(x, y)`: bilinear on the quad
    /// grid, quad `(qx, qy)` centred on pixel `2 qx + 0.5`.
    #[inline]
    fn at(&self, x: usize, y: usize) -> f32 {
        let fx = ((x as f32 - 0.5) * 0.5).clamp(0.0, (self.qw - 1) as f32);
        let fy = ((y as f32 - 0.5) * 0.5).clamp(0.0, (self.qh - 1) as f32);
        let (x0, y0) = (fx.floor() as usize, fy.floor() as usize);
        let (x1, y1) = ((x0 + 1).min(self.qw - 1), (y0 + 1).min(self.qh - 1));
        let (tx, ty) = (fx - x0 as f32, fy - y0 as f32);
        let m = |x: usize, y: usize| self.member[y * self.qw + x];
        let top = m(x0, y0) + (m(x1, y0) - m(x0, y0)) * tx;
        let bottom = m(x0, y1) + (m(x1, y1) - m(x0, y1)) * tx;
        top + (bottom - top) * ty
    }

    /// Key a developed `width x height` interleaved RGB16 photograph.
    pub(crate) fn apply(&self, rgb: &mut [u16], width: usize, height: usize) {
        assert_eq!(rgb.len(), width * height * 3);
        rgb.par_chunks_mut(width * 3)
            .enumerate()
            .for_each(|(y, row)| {
                let (pixels, _) = row.as_chunks_mut::<3>();
                for (x, px) in pixels.iter_mut().enumerate() {
                    let keep = 1.0 - self.at(x, y);
                    if keep >= 1.0 {
                        continue;
                    }
                    for c in px {
                        *c = (f32::from(*c) * keep.max(0.0) + 0.5) as u16;
                    }
                }
            });
    }
}

/// Key `rgb` when [`ENV`] asks for it on a toned render; says why not
/// otherwise.
pub(crate) fn apply_if_requested(
    rgb: &mut [u16],
    width: usize,
    height: usize,
    toned: bool,
    lum: impl Fn(usize, usize) -> f32 + Sync,
) -> Result<()> {
    if !enabled()? {
        return Ok(());
    }
    if !toned {
        eprintln!("tone ground key : not applied: this render has no tone rendering ({ENV}=key)");
        return Ok(());
    }
    match Key::measure(width / 2, height / 2, lum) {
        Ok(key) => key.apply(rgb, width, height),
        Err(why) => eprintln!("tone ground key : not applied: {why} ({ENV}=key)"),
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn membership_is_one_at_the_threshold_and_zero_a_feather_above() {
        assert_eq!(membership(0.5, 1.0), 1.0);
        assert_eq!(membership(1.0, 1.0), 1.0);
        assert_eq!(membership(2f32.powf(SOFT_STOPS), 1.0), 0.0);
        let mid = membership(2f32.powf(0.5 * SOFT_STOPS), 1.0);
        assert!((mid - 0.5).abs() < 1e-5, "{mid}");
        assert_eq!(membership(f32::NAN, 1.0), 1.0);
    }

    #[test]
    fn the_disc_maximum_reaches_exactly_the_radius() {
        let (w, h) = (21, 21);
        let mut v = vec![0f32; w * h];
        v[10 * w + 10] = 1.0;
        let m = disc_max(&v, w, h, 4);
        assert_eq!(m[10 * w + 14], 1.0);
        assert_eq!(m[10 * w + 15], 0.0);
        assert_eq!(m[14 * w + 10], 1.0);
        // (3, 3) is outside a disc of 4 (18 > 16): the disc is not a square.
        assert_eq!(m[13 * w + 13], 0.0);
        assert_eq!(m[12 * w + 13], 1.0);
    }

    /// A dark noisy ground with a one-quad bright line (a seta) and a dim
    /// disc (a leg): the ground develops exactly 0, the seta and the leg are
    /// kept whole.
    #[test]
    fn the_ground_is_black_and_a_thin_bright_line_survives() {
        let (qw, qh) = (256usize, 256usize);
        let mut seed = 0x2545_F491_4F6C_DD1Du64;
        let mut noise = || {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            (seed >> 40) as f32 / (1u64 << 24) as f32
        };
        let lum: Vec<f32> = (0..qw * qh)
            .map(|i| {
                let (x, y) = ((i % qw) as f32, (i / qw) as f32);
                let ground = 1e-4 * (1.0 + 0.3 * noise());
                let leg = if (x - 190.0).powi(2) + (y - 190.0).powi(2) < 900.0 {
                    3e-3
                } else {
                    0.0
                };
                let seta = if (y - 60.0).abs() < 0.5 && (40.0..120.0).contains(&x) {
                    2e-3
                } else {
                    0.0
                };
                ground + leg + seta
            })
            .collect();
        let key = Key::measure(qw, qh, |x, y| lum[y * qw + x]).expect("a key");
        let (w, h) = (2 * qw, 2 * qh);
        let mut rgb = vec![40000u16; w * h * 3];
        key.apply(&mut rgb, w, h);
        let px = |x: usize, y: usize| rgb[(y * w + x) * 3];
        assert_eq!(px(20, 400), 0, "ground");
        assert_eq!(px(480, 20), 0, "ground");
        assert_eq!(px(160, 121), 40000, "seta");
        assert_eq!(px(380, 380), 40000, "leg");
    }

    /// Failing input for the guards: the same frame on a grey card (the
    /// darkest flat region is the ground, but it is not dark), and a dark
    /// flat patch inside a subject that fills the frame.
    #[test]
    fn a_light_ground_or_a_small_dark_patch_is_not_keyed() {
        let (qw, qh) = (256usize, 256usize);
        let grey: Vec<f32> = (0..qw * qh)
            .map(|i| {
                let (x, y) = ((i % qw) as f32, (i / qw) as f32);
                let ground = 0.18 * (1.0 + 0.01 * ((x * 0.7).sin() + (y * 1.3).cos()));
                if (x - 128.0).powi(2) + (y - 128.0).powi(2) < 2500.0 {
                    0.6
                } else {
                    ground
                }
            })
            .collect();
        let why = Key::measure(qw, qh, |x, y| grey[y * qw + x])
            .err()
            .expect("a grey card is not keyed");
        assert!(why.contains("not a dark ground"), "{why}");
        // Subject texture everywhere but one dark flat 48 x 48 quad patch.
        let filled: Vec<f32> = (0..qw * qh)
            .map(|i| {
                let (x, y) = ((i % qw) as f32, (i / qw) as f32);
                if (100.0..148.0).contains(&x) && (100.0..148.0).contains(&y) {
                    1e-4 * (1.0 + 0.01 * (x * 0.9).sin())
                } else {
                    0.05 * (1.2 + (x * 0.8).sin() * (y * 0.6).cos())
                }
            })
            .collect();
        assert!(Key::measure(qw, qh, |x, y| filled[y * qw + x]).is_err());
    }
}

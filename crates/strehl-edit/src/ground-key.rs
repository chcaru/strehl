//! Measuring the ground key (the engine's GT1, `strehl-cli`'s
//! `tone-ground.rs` and `tone_subject::measure_ground_region`, ported) from a
//! scene-linear master, to seed Develop's backdrop. The master is not
//! changed: the key is a rendering decision the user can edit or remove.
//!
//! The background is the largest 4-connected region of dark, flat blocks of
//! 16 x 16 quads (2 x 2 pixels), independent of any subject outline. It must
//! be a dark ground (median luminance at most 1/128 of the master's white)
//! covering at least 10 % of the frame. The key is the neighbourhood stage's
//! own operator ([`crate::neighbourhood`]), run at full resolution: its
//! threshold is one stop over the 99.9th percentile of the key over
//! background blocks whose eight neighbours are background too.
use rayon::prelude::*;

use crate::neighbourhood::{GroundKernel, Neighbourhood};
use crate::{Backdrop, BackdropKey, DevelopmentRecipe, ImageOrigin, LinearImage, recipe::luma};

/// Side of a ground block, quads.
const BLOCK: usize = 16;
/// A ground block's median is at most this multiple of the frame's 5th
/// percentile of block medians.
const DARK: f32 = 2.0;
/// A ground block's 95th percentile is at most this multiple of its median.
const FLAT: f32 = 1.5;
/// The background region covers at least this share of the frame.
const MIN_REGION: f64 = 0.02;
/// The key is for a dark ground: the background's median luminance is at
/// most this. The green scarab's black velvet reads 0.00047.
const DARK_GROUND: f32 = 1.0 / 128.0;
/// The background covers at least this share of the frame to be keyed.
const MIN_SHARE: f64 = 0.10;
/// The background's percentile of the key the threshold starts from.
const KEY_PCT: f64 = 99.9;
/// The threshold sits this many stops over that percentile.
const MARGIN_STOPS: f32 = 1.0;
/// Width of the feather above the threshold, stops.
pub const GROUND_SOFT_STOPS: f32 = 1.0;
/// Rows of key computed at once.
const BAND_ROWS: usize = 256;

/// What [`measure_ground_key`] found.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct GroundKey {
    /// The seeded backdrop: [`BackdropKey::Ground`], enabled.
    pub backdrop: Backdrop,
    /// The background region's share of the frame.
    pub background_share: f64,
    /// Its median luminance (the pedestal), master units.
    pub median: f32,
    /// The background's [`KEY_PCT`]th percentile of the key.
    pub percentile: f32,
}

fn percentile(v: &mut [f32], pct: f64) -> f32 {
    let k = (((pct / 100.0) * (v.len() - 1) as f64).round() as usize).min(v.len() - 1);
    *v.select_nth_unstable_by(k, f32::total_cmp).1
}

/// The background region on a `qw x qh` quad grid of luminance `lum`: its
/// median luminance, its share of the frame, and one flag per block.
fn ground_region(lum: &[f32], qw: usize, qh: usize) -> Result<(f32, f64, Vec<bool>), String> {
    let (bw, bh) = (qw / BLOCK, qh / BLOCK);
    if bw * bh < 64 {
        return Err("the frame is too small for ground blocks".into());
    }
    let stats: Vec<(f32, f32)> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw, b / bw);
            let mut v: Vec<f32> = Vec::with_capacity(BLOCK * BLOCK);
            for y in by * BLOCK..(by + 1) * BLOCK {
                v.extend(
                    lum[y * qw + bx * BLOCK..y * qw + (bx + 1) * BLOCK]
                        .iter()
                        .filter(|l| l.is_finite()),
                );
            }
            if v.len() * 2 < BLOCK * BLOCK {
                return (f32::NAN, f32::NAN);
            }
            let m = percentile(&mut v, 50.0);
            (m, percentile(&mut v, 95.0))
        })
        .collect();
    let mut medians: Vec<f32> = stats
        .iter()
        .map(|s| s.0)
        .filter(|m| m.is_finite())
        .collect();
    if medians.len() < 64 {
        return Err("too few measurable blocks".into());
    }
    let floor = percentile(&mut medians, 5.0);
    if floor <= 0.0 {
        return Err(format!(
            "the darkest blocks are at or under zero ({floor:.6})"
        ));
    }
    let candidate: Vec<bool> = stats
        .iter()
        .map(|&(m, p95)| m.is_finite() && m <= DARK * floor && p95 <= FLAT * m)
        .collect();
    // The largest 4-connected region of candidates.
    let mut label = vec![u32::MAX; bw * bh];
    let (mut best, mut best_len) = (u32::MAX, 0usize);
    let mut stack = Vec::new();
    let mut next = 0u32;
    for start in 0..bw * bh {
        if !candidate[start] || label[start] != u32::MAX {
            continue;
        }
        let mut len = 0usize;
        label[start] = next;
        stack.push(start);
        while let Some(i) = stack.pop() {
            len += 1;
            let (x, y) = (i % bw, i / bw);
            let mut visit = |j: usize| {
                if candidate[j] && label[j] == u32::MAX {
                    label[j] = next;
                    stack.push(j);
                }
            };
            if x > 0 {
                visit(i - 1);
            }
            if x + 1 < bw {
                visit(i + 1);
            }
            if y > 0 {
                visit(i - bw);
            }
            if y + 1 < bh {
                visit(i + bw);
            }
        }
        if len > best_len {
            (best, best_len) = (next, len);
        }
        next += 1;
    }
    let share = best_len as f64 / (bw * bh) as f64;
    if share < MIN_REGION {
        return Err(format!(
            "no background region: the largest dark flat region is {:.2} % of the frame (needs {:.0} %)",
            100.0 * share,
            100.0 * MIN_REGION
        ));
    }
    let mut v: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .filter(|&b| label[b] == best)
        .flat_map_iter(|b| {
            let (bx, by) = (b % bw, b / bw);
            (by * BLOCK..(by + 1) * BLOCK)
                .flat_map(move |y| (bx * BLOCK..(bx + 1) * BLOCK).map(move |x| lum[y * qw + x]))
        })
        .filter(|l| l.is_finite())
        .collect();
    let median = percentile(&mut v, 50.0);
    Ok((median, share, label.iter().map(|&l| l == best).collect()))
}

/// Measure the ground key of a scene-linear master. `Err` says why there is
/// none (not a dark ground, too small a background, nothing to key on).
pub fn measure_ground_key(image: &LinearImage) -> Result<GroundKey, String> {
    if image.origin != ImageOrigin::SceneLinear {
        return Err("the photograph is not a scene-linear master".into());
    }
    let (w, h) = (image.width as usize, image.height as usize);
    if image.pixels.len() != w * h * 3 {
        return Err("the photograph's samples do not match its size".into());
    }
    // Quad luminance: the mean of each 2 x 2 pixels' luminance.
    let (qw, qh) = (w / 2, h / 2);
    let px = |x: usize, y: usize| {
        let i = (y * w + x) * 3;
        luma([image.pixels[i], image.pixels[i + 1], image.pixels[i + 2]])
    };
    let mut lum = vec![0.0f32; qw * qh];
    lum.par_chunks_mut(qw.max(1))
        .enumerate()
        .for_each(|(qy, line)| {
            for (qx, l) in line.iter_mut().enumerate() {
                let (x, y) = (2 * qx, 2 * qy);
                *l = 0.25 * (px(x, y) + px(x + 1, y) + px(x, y + 1) + px(x + 1, y + 1));
            }
        });
    let (median, share, region) = ground_region(&lum, qw, qh)?;
    drop(lum);
    if median.is_nan() || median > DARK_GROUND {
        return Err(format!(
            "the background's median luminance {median:.5} is over {DARK_GROUND:.5}: not a dark ground"
        ));
    }
    if share < MIN_SHARE {
        return Err(format!(
            "the background covers {:.1} % of the frame, under {:.0} %",
            100.0 * share,
            100.0 * MIN_SHARE
        ));
    }
    let (bw, bh) = (qw / BLOCK, qh / BLOCK);
    let kernel = GroundKernel::new(image.width.max(image.height));
    // The threshold reads background blocks whose eight neighbours are
    // background too: the blur and the disc carry subject light into the
    // blocks beside it (a block, 32 px, is wider than their reach, 17 px on
    // a 9504 px master).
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
    let counted = |x: usize, y: usize| {
        let (bx, by) = (x / (2 * BLOCK), y / (2 * BLOCK));
        bx < bw && by < bh && region[by * bw + bx] && inner[by * bw + bx]
    };
    let recipe = DevelopmentRecipe::default();
    let stage = Neighbourhood::new(image, &recipe);
    let mut in_ground: Vec<f32> = Vec::new();
    for top in (0..h).step_by(BAND_ROWS) {
        let rows = BAND_ROWS.min(h - top);
        if !(top..top + rows).any(|y| (0..w).step_by(2 * BLOCK).any(|x| counted(x, y))) {
            continue;
        }
        let key = stage.ground_key([0, top as i64], [w, rows], median, &kernel);
        let found: Vec<f32> = key
            .par_chunks(w)
            .enumerate()
            .flat_map_iter(|(row, line)| {
                line.iter()
                    .enumerate()
                    .filter(move |(x, _)| counted(*x, top + row))
                    .map(|(_, k)| *k)
            })
            .collect();
        in_ground.extend(found);
    }
    if in_ground.is_empty() {
        return Err("the background region has no block inside it".into());
    }
    let p = percentile(&mut in_ground, KEY_PCT);
    if p.is_nan() || p <= 0.0 {
        return Err(format!(
            "the background's p{KEY_PCT} key is {p:.3e}: nothing over its median to key on"
        ));
    }
    let threshold = p * MARGIN_STOPS.exp2();
    let backdrop = Backdrop {
        threshold,
        softness: GROUND_SOFT_STOPS,
        key: BackdropKey::Ground,
        enabled: true,
        pedestal: median,
    };
    backdrop
        .validate()
        .map_err(|e| format!("the measured key is out of range: {e:#}"))?;
    Ok(GroundKey {
        backdrop,
        background_share: share,
        median,
        percentile: p,
    })
}

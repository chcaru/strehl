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
/// [`MIN_SHARE`] for the robust region ([`robust_region`]): the union of the
/// ground's pockets. The butterfly of 2026-12-07 shows its ground in four
/// pockets between wing, body and frame edge, 10.0 % of the frame together.
pub const ROBUST_MIN_SHARE: f64 = 0.05;
/// A pocket of ground joins the robust region from this share of the frame
/// (the ground seen through a wing's cells is smaller and is left out).
const ROBUST_MIN_POCKET: f64 = 0.002;
/// The floor percentiles the robust region tries, darkest first. The ground
/// is among the darkest quarter of the frame's blocks; a higher floor reaches
/// the subject's dim defocused light (on the close weevil tile the 50th
/// percentile found "ground" at 1 % of white).
const ROBUST_FLOOR_PCTS: [f64; 5] = [5.0, 10.0, 15.0, 20.0, 25.0];
/// The robust region's largest pocket covers at least this share of the
/// frame. The four grounds of 2026-12 have one of 6.2 to 61 %; the close
/// weevil tile, whose dark is gaps between defocused legs and glint discs,
/// has scattered pockets of at most 2.1 % (keying them cut its dim discs).
const ROBUST_MIN_LARGEST: f64 = 0.04;

fn min_share(robust: bool) -> f64 {
    if robust { ROBUST_MIN_SHARE } else { MIN_SHARE }
}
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
fn ground_region(
    lum: &[f32],
    qw: usize,
    qh: usize,
    robust: bool,
) -> Result<(f32, f64, Vec<bool>), String> {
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
    if robust {
        let (region, share) = robust_region(&stats, bw, bh, DARK, FLAT, MIN_REGION)?;
        let mut v: Vec<f32> = (0..bw * bh)
            .into_par_iter()
            .filter(|&b| region[b])
            .flat_map_iter(|b| {
                let (bx, by) = (b % bw, b / bw);
                (by * BLOCK..(by + 1) * BLOCK)
                    .flat_map(move |y| (bx * BLOCK..(bx + 1) * BLOCK).map(move |x| lum[y * qw + x]))
            })
            .filter(|l| l.is_finite())
            .collect();
        let median = percentile(&mut v, 50.0);
        return Ok((median, share, region));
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

/// The background blocks by the robust rule (`STREHL_GROUND_REGION=robust`,
/// fix-finish-2026-12-09) from each block's luminance `(median, p95)` on a
/// `bw x bh` grid, and their share of the frame; the engine's
/// `tone-subject.rs` calls it too, with its own constants.
///
/// The first rule takes the frame's 5th percentile of block medians as the
/// ground's floor and keeps the largest connected region of blocks at most
/// `dark` times over it. Two masters of 2026-12-05 defeat it: beside the
/// subject an under-black rim (block medians at or under zero, 3.5 to 5.4 %
/// of the blocks on the striped scarab and the life-size weevil) is the
/// frame's darkest population, so the floor sits under the ground and no
/// ground block qualifies; and the butterfly's ground is four pockets the
/// wings separate, the largest 6.2 % of the frame. So the floor is the first
/// of [`ROBUST_FLOOR_PCTS`] that is over zero and gives a connected region of
/// at least `min_region` (and [`ROBUST_MIN_LARGEST`]) of the frame, and the
/// region is the union of every
/// pocket of at least [`ROBUST_MIN_POCKET`]. Blocks the rule keeps are dark
/// and flat by the same tests as before; the caller still requires a dark
/// ground and [`ROBUST_MIN_SHARE`].
pub fn robust_region(
    stats: &[(f32, f32)],
    bw: usize,
    bh: usize,
    dark: f32,
    flat: f32,
    min_region: f64,
) -> Result<(Vec<bool>, f64), String> {
    let n = bw * bh;
    let mut medians: Vec<f32> = stats
        .iter()
        .map(|s| s.0)
        .filter(|m| m.is_finite())
        .collect();
    if medians.len() < 64 || stats.len() != n {
        return Err("too few measurable blocks".into());
    }
    let mut largest_seen = 0.0f64;
    for pct in ROBUST_FLOOR_PCTS {
        let floor = percentile(&mut medians, pct);
        if floor.is_nan() || floor <= 0.0 {
            continue;
        }
        let candidate: Vec<bool> = stats
            .iter()
            .map(|&(m, p95)| m.is_finite() && m > 0.0 && m <= dark * floor && p95 <= flat * m)
            .collect();
        let (label, sizes) = components(&candidate, bw, bh);
        let largest = sizes.iter().copied().max().unwrap_or(0);
        largest_seen = largest_seen.max(largest as f64 / n as f64);
        if (largest as f64) < min_region.max(ROBUST_MIN_LARGEST) * n as f64 {
            continue;
        }
        let keep: Vec<bool> = sizes
            .iter()
            .map(|&s| s as f64 >= ROBUST_MIN_POCKET * n as f64)
            .collect();
        let region: Vec<bool> = label
            .iter()
            .map(|&l| l != u32::MAX && keep[l as usize])
            .collect();
        let share = region.iter().filter(|&&r| r).count() as f64 / n as f64;
        return Ok((region, share));
    }
    Err(format!(
        "no background region: the largest dark flat region at any floor is {:.2} % of the \
         frame (needs {:.0} %)",
        100.0 * largest_seen,
        100.0 * min_region.max(ROBUST_MIN_LARGEST)
    ))
}

/// 4-connected components of `mask` on a `bw x bh` grid: a label per block
/// (`u32::MAX` outside the mask) and each component's size.
fn components(mask: &[bool], bw: usize, bh: usize) -> (Vec<u32>, Vec<usize>) {
    let mut label = vec![u32::MAX; bw * bh];
    let mut sizes = Vec::new();
    let mut stack = Vec::new();
    for start in 0..bw * bh {
        if !mask[start] || label[start] != u32::MAX {
            continue;
        }
        let next = sizes.len() as u32;
        let mut len = 0usize;
        label[start] = next;
        stack.push(start);
        while let Some(i) = stack.pop() {
            len += 1;
            let (x, y) = (i % bw, i / bw);
            let mut visit = |j: usize| {
                if mask[j] && label[j] == u32::MAX {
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
        sizes.push(len);
    }
    (label, sizes)
}

/// Measure the ground key of a scene-linear master. `Err` says why there is
/// none (not a dark ground, too small a background, nothing to key on). The
/// region rule is [`crate::finish_switches::ground_region_robust`]'s.
pub fn measure_ground_key(image: &LinearImage) -> Result<GroundKey, String> {
    measure_ground_key_with(image, crate::finish_switches::ground_region_robust())
}

/// The recipe a photograph opens with: a dark ground is measured from the
/// master and seeded as the backdrop's ground key (the engine's GT1, which
/// keys `result.tiff`; owner, 2026-12-05: measured in Develop, not baked into
/// the master, and offered for photographs already edited too). A recipe
/// that has a backdrop keeps it, and one whose seeded key was removed
/// (`ground_key_seeded`) is not seeded again. `robust` is the region rule
/// ([`measure_ground_key_with`]). The desktop's Develop calls it on opening
/// and the command line's `develop --seed-ground-key` the same way.
pub fn seed_ground_key(
    image: &LinearImage,
    mut recipe: DevelopmentRecipe,
    robust: bool,
) -> DevelopmentRecipe {
    if recipe.backdrop.is_some()
        || recipe.ground_key_seeded
        || image.origin != ImageOrigin::SceneLinear
    {
        return recipe;
    }
    let started = std::time::Instant::now();
    match measure_ground_key_with(image, robust) {
        Ok(key) => {
            eprintln!(
                "ground key      : seeded on opening ({:.2} s): background {:.1} % of the frame, \
                 pedestal {:.6}, threshold {:.6}",
                started.elapsed().as_secs_f64(),
                100.0 * key.background_share,
                key.median,
                key.backdrop.threshold
            );
            recipe.backdrop = Some(key.backdrop);
            recipe.ground_key_seeded = true;
        }
        Err(why) => eprintln!(
            "ground key      : not seeded ({:.2} s): {why}",
            started.elapsed().as_secs_f64()
        ),
    }
    recipe
}

/// [`measure_ground_key`] under an explicit region rule: `robust` the union
/// of the ground's pockets ([`robust_region`], the default since
/// 2026-12-09), else the largest connected region alone (the first rule).
/// The desktop passes its own setting.
pub fn measure_ground_key_with(image: &LinearImage, robust: bool) -> Result<GroundKey, String> {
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
    let (median, share, region) = ground_region(&lum, qw, qh, robust)?;
    drop(lum);
    // The robust rule reads the median against the baseline's range (the
    // master's white is not 1: 0.18 on the close weevil tile).
    let range = match image.baseline {
        Some(b) if robust => b.white - b.black,
        _ => 1.0,
    };
    if median.is_nan() || median > DARK_GROUND * range {
        return Err(format!(
            "the background's median luminance {median:.5} is over {DARK_GROUND:.5}: not a dark ground"
        ));
    }
    if share < min_share(robust) {
        return Err(format!(
            "the background covers {:.1} % of the frame, under {:.0} %",
            100.0 * share,
            100.0 * min_share(robust)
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

#[cfg(test)]
mod tests {
    use super::*;

    /// Block statistics of a frame: subject blocks bright and textured,
    /// ground blocks dark and flat at `ground`, optional dark rim blocks at
    /// `rim` (under-black when `rim <= 0`), and a grid of `bw x bh`.
    fn stats(bw: usize, bh: usize, f: impl Fn(usize, usize) -> Option<f32>) -> Vec<(f32, f32)> {
        (0..bw * bh)
            .map(|i| match f(i % bw, i / bw) {
                Some(m) if m > 0.0 => (m, 1.2 * m),
                Some(m) => (m, 1e-5),
                None => (0.05, 0.2),
            })
            .collect()
    }

    /// A ground in four pockets (corners), none 10 % alone, and a subject
    /// with an under-black rim: the first rule fails on both counts, the
    /// robust rule finds every pocket and leaves the rim and subject out.
    #[test]
    fn the_robust_region_survives_an_under_black_rim_and_pockets() {
        let (bw, bh) = (100usize, 60usize);
        let s = stats(bw, bh, |x, y| {
            let corner = !(22..78).contains(&x) && !(15..45).contains(&y);
            let rim = (25..75).contains(&x) && (y == 5 || y == 54);
            if corner {
                Some(4e-4 * (1.0 + 0.1 * ((x * 7 + y * 3) % 5) as f32 / 5.0))
            } else if rim {
                Some(-1e-5)
            } else if (22..78).contains(&x) && (5..55).contains(&y) {
                None
            } else if x % 9 == 0 {
                Some(0.0) // a few blocks exactly at zero
            } else {
                None
            }
        });
        let (region, share) = robust_region(&s, bw, bh, DARK, FLAT, MIN_REGION).expect("a region");
        assert!((share - 4.0 * 22.0 * 15.0 / 6000.0).abs() < 1e-9, "{share}");
        assert!(region[0] && region[bw - 1] && region[(bh - 1) * bw] && region[bw * bh - 1]);
        assert!(!region[5 * bw + 30], "the rim is not ground");
        assert!(!region[30 * bw + 50], "the subject is not ground");
    }

    /// Failing input: a frame of subject texture with no dark flat region
    /// has no robust region either.
    #[test]
    fn no_dark_flat_region_is_still_no_region() {
        let (bw, bh) = (40usize, 30usize);
        let s: Vec<(f32, f32)> = (0..bw * bh)
            .map(|i| {
                let m = 0.02 + 0.01 * (i % 7) as f32;
                (m, 3.0 * m)
            })
            .collect();
        assert!(robust_region(&s, bw, bh, DARK, FLAT, MIN_REGION).is_err());
    }
}

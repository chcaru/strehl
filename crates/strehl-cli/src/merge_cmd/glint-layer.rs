//! GS3 of the specular-subject plan, as the night of 2026-12-07 measured it
//! (`STREHL_GLINT_LAYER=depth`; on by default for part of 2026-12-07, off
//! again after the independent review found ghosts): the glints drawn from the frames at
//! their own measured focus, as a layer beside the election, and the
//! election's picture everywhere else.
//!
//! # Why
//!
//! On the green scarab (`stack-1796268703331-23913`) the default render draws
//! compact glints at about twice the area of the single short frame at their
//! own focus, as defocused discs with rims (glints lane,
//! `experiments/night-2026-12-07/glints.md`), and the glint's focus is its
//! surface's within about a plane. The election chooses per coefficient: in
//! the coarser bands a defocused disc of a bright glint carries more energy
//! than the in-focus point, so those bands come from frames far from focus
//! and the collapse puts a disc under the point
//! (`experiments/night-2026-12-07/gs3.md`, the cause measured on the merge's
//! own per-band choices). Depth-guided fusion draws the glints compact but
//! hazes dark legs (GS2), because it changes every pixel's weights.
//!
//! # What this does
//!
//! * **During the fold**, every placed frame `k` is also accumulated into a
//!   layer `G = sum_k w_k x_k / sum_k w_k`, per folded plane, at level 0. The
//!   weight is the frame's measured focus at that place: the depth
//!   measurement's finest-band energy (`depth_guide`'s band 0, the energies the
//!   fold already measures for the optical restoration), summed over each
//!   8 px cell's 3 x 3 neighbourhood, scaled by [`SCALE`], raised to
//!   [`POWER_ENV`] (default [`POWER`]), capped at [`W_MAX`], and read
//!   bilinearly between cell centres. Where a glint is, its own sharpest
//!   frames carry by far the most energy, so the layer is the glint at its
//!   own focus, with the surface around it at that focus.
//! * **After the fold**, a soft mask of the glints from the data: a core
//!   where the election or the layer is at least [`CORE`] times the local
//!   body level (the median of 16 px blocks, the largest over each block's
//!   3 x 3 neighbourhood, never below half the subject's level), ramping in
//!   from half that; grown by [`RADIUS`] plane px (the defocused disc the
//!   election draws) and feathered by a box of half that.
//! * **After the restoration and the chroma smoothing**, which see the
//!   election exactly as without the layer, the layer is blended into the
//!   full-resolution picture: `p + m (t - p)` where `m > 0`, with `t` the
//!   layer at the cores and, in the grown ring, the darker of the layer and
//!   the picture ([`RING_ENV`]): the ring removes the election's disc and
//!   adds no light. Where `m = 0` every sample keeps its bits.
//!
//! Every operation is an f32 add, multiply, compare or a division of the
//! totals, in a fixed order per pixel, so the layer is the same whatever the
//! thread count. Refused (off with a line saying why) without the fold's depth
//! energies, in the lateral-colour preview, and with the temporal consumer.
use super::*;
use std::sync::Mutex;

pub(super) const ENV: &str = "STREHL_GLINT_LAYER";
/// Experiment: the power of the weight (1 to 4).
pub(super) const POWER_ENV: &str = "STREHL_GLINT_LAYER_POWER";
/// Experiment: the core threshold, a multiple of the local body level.
pub(super) const CORE_ENV: &str = "STREHL_GLINT_LAYER_CORE";
/// Experiment: the mask's growth, plane px.
pub(super) const RADIUS_ENV: &str = "STREHL_GLINT_LAYER_RADIUS";
/// Experiment: what the grown ring takes, `min` (default: the darker of the
/// layer and the election, so the ring removes a disc and never adds light)
/// or `layer` (the layer itself).
pub(super) const RING_ENV: &str = "STREHL_GLINT_LAYER_RING";

/// Cell side of the energies, plane px (`depth_guide::RECORD_CELL`).
const CELL: usize = 8;
/// The energies' scale before the power (a power of two, exact).
pub(super) const SCALE: f32 = 1.0 / 1024.0;
/// The largest weight (keeps the totals finite at any power).
pub(super) const W_MAX: f32 = 1.0e30;
pub(super) const POWER: u32 = 4;
/// Whether the layer runs when [`ENV`] is unset. Off since the independent
/// review of 2026-12-07 (`experiments/software-round-2026-12-07/review.md`):
/// the noise-driven weight pastes defocused light as blocky ghosts beside
/// silhouettes and over dark wing membrane, and the layer is not restored.
const DEFAULT_ON: bool = false;
const CORE: f32 = 8.0;
const RADIUS: usize = 4;
/// Side of the body level's blocks, plane px.
const BODY_BLOCK: usize = 16;

#[derive(Clone, Copy, Debug)]
pub(super) struct Settings {
    pub power: u32,
    pub core: f32,
    pub radius: usize,
    /// The ring takes the darker of the layer and the election.
    pub ring_min: bool,
    /// [`ENV`] was set (not the default): a render that cannot carry the
    /// layer says so.
    pub asked: bool,
}

fn parse_env<T: std::str::FromStr>(name: &str) -> Result<Option<T>> {
    match std::env::var(name) {
        Err(std::env::VarError::NotPresent) => Ok(None),
        Err(e) => Err(e).context(name.to_string()),
        Ok(v) if v.trim().is_empty() => Ok(None),
        Ok(v) => v
            .trim()
            .parse::<T>()
            .map(Some)
            .map_err(|_| anyhow::anyhow!("{name}={v:?} is not a number")),
    }
}

/// The layer's settings when [`ENV`] (or the default) asks for it; `None`
/// when off.
pub(super) fn settings() -> Result<Option<Settings>> {
    let (on, asked) = match std::env::var(ENV) {
        Err(std::env::VarError::NotPresent) => (DEFAULT_ON, false),
        Err(e) => return Err(e).context(ENV),
        Ok(v) => match v.trim() {
            "" => (DEFAULT_ON, false),
            "0" | "off" => (false, true),
            "1" | "on" | "depth" => (true, true),
            other => anyhow::bail!("{ENV}={other:?} is not off or depth"),
        },
    };
    if !on {
        return Ok(None);
    }
    let power = parse_env::<u32>(POWER_ENV)?.unwrap_or(POWER);
    ensure!((1..=4).contains(&power), "{POWER_ENV} must be 1 to 4");
    let core = parse_env::<f32>(CORE_ENV)?.unwrap_or(CORE);
    ensure!(
        core.is_finite() && (2.0..=64.0).contains(&core),
        "{CORE_ENV} must be 2 to 64"
    );
    let radius = parse_env::<usize>(RADIUS_ENV)?.unwrap_or(RADIUS);
    ensure!(radius <= 16, "{RADIUS_ENV} must be 0 to 16");
    let ring_min = match std::env::var(RING_ENV).ok().as_deref().map(str::trim) {
        None | Some("") | Some("min") => true,
        Some("layer") => false,
        Some(other) => anyhow::bail!("{RING_ENV}={other:?} is not min or layer"),
    };
    Ok(Some(Settings {
        power,
        core,
        radius,
        ring_min,
        asked,
    }))
}

struct Layer {
    w: usize,
    h: usize,
    settings: Settings,
    /// `sum_k w_k x_k` per plane; empty until a frame is added on the host,
    /// or filled from the device's totals.
    num: Vec<Vec<f32>>,
    /// `sum_k w_k`.
    den: Vec<f32>,
    planes: usize,
    frames: usize,
    /// The weight image of the frame being added (reused).
    weights: Vec<f32>,
    /// Whether the device accumulates (its totals arrive at the end).
    device: bool,
}

static LAYER: Mutex<Option<Layer>> = Mutex::new(None);

fn layer() -> std::sync::MutexGuard<'static, Option<Layer>> {
    LAYER.lock().unwrap_or_else(|e| e.into_inner())
}

/// Clears the layer when the render ends, however it ends.
pub(super) struct Guard;

impl Drop for Guard {
    fn drop(&mut self) {
        *layer() = None;
    }
}

/// Start the layer for a fold of `planes` planes of `w x h`, when asked for
/// and the fold measures its depth energies ([`depth_guide::tap_active`]).
pub(super) fn begin(w: usize, h: usize, planes: usize, temporal: bool) -> Result<Option<Guard>> {
    reset();
    let Some(settings) = settings()? else {
        return Ok(None);
    };
    if ca_refine::preview_active() {
        return Ok(None);
    }
    let why = if temporal {
        Some("the temporal consumer folds its own way")
    } else if !depth_guide::tap_active() {
        Some("it needs the depth energies the fold measures for the optical restoration")
    } else if w / CELL < 2 || h / CELL < 2 {
        Some("the frame is too small")
    } else {
        None
    };
    if let Some(why) = why {
        // On by default, a render without the fold's depth energies (every
        // stack the optical restoration does not run on) carries no glint
        // layer and says nothing; asked for, it says why not.
        if settings.asked || depth_guide::tap_active() {
            eprintln!("glint layer     : off -- {why} ({ENV})");
        }
        return Ok(None);
    }
    eprintln!(
        "glint layer     : on ({ENV}{}): weight = (3 x 3 cells' finest-band energy / 1024)^{}, \
         core {} x the body level, grown {} plane px, the ring {}",
        if settings.asked {
            "=depth"
        } else {
            ", default; =off disables it"
        },
        settings.power,
        settings.core,
        settings.radius,
        if settings.ring_min {
            "only darkening"
        } else {
            "the layer"
        }
    );
    *layer() = Some(Layer {
        w,
        h,
        settings,
        num: Vec::new(),
        den: Vec::new(),
        planes,
        frames: 0,
        weights: Vec::new(),
        device: false,
    });
    Ok(Some(Guard))
}

/// Whether a layer is being accumulated.
pub(super) fn active() -> bool {
    layer().is_some()
}

/// The layer's power, when active (the device's kernels take it).
pub(super) fn power() -> Option<u32> {
    layer().as_ref().map(|l| l.settings.power)
}

/// One frame's cell weights from its band-0 cell energies (`cw x ch`):
/// the 3 x 3 neighbourhood's sum (edge clamped, row-major from the top
/// left), times [`SCALE`], to the `power`, at most [`W_MAX`].
pub(super) fn cell_weights(e0: &[f32], cw: usize, ch: usize, power: u32) -> Vec<f32> {
    (0..cw * ch)
        .map(|c| {
            let (cy, cx) = ((c / cw) as isize, (c % cw) as isize);
            let mut s = 0f32;
            for dy in -1..=1isize {
                let y = (cy + dy).clamp(0, ch as isize - 1) as usize;
                for dx in -1..=1isize {
                    let x = (cx + dx).clamp(0, cw as isize - 1) as usize;
                    s += e0[y * cw + x];
                }
            }
            let z = s * SCALE;
            let mut v = z;
            for _ in 1..power {
                v *= z;
            }
            v.min(W_MAX)
        })
        .collect()
}

/// A cell-centre coordinate's lower cell and fraction: `(p - 3.5) / 8`,
/// clamped to the grid (exact in f32 for any plane size).
#[inline]
fn at_axis(p: usize, n: usize) -> (usize, usize, f32) {
    let f = ((p as f32 - 3.5) * 0.125).clamp(0.0, (n - 1) as f32);
    let i0 = f as usize;
    (i0, (i0 + 1).min(n - 1), f - i0 as f32)
}

/// The weight at pixel `(x, y)`: bilinear between cell centres.
#[inline]
pub(super) fn weight_at(cells: &[f32], cw: usize, ch: usize, x: usize, y: usize) -> f32 {
    let (x0, x1, tx) = at_axis(x, cw);
    let (y0, y1, ty) = at_axis(y, ch);
    let a = cells[y0 * cw + x0];
    let b = cells[y0 * cw + x1];
    let c = cells[y1 * cw + x0];
    let d = cells[y1 * cw + x1];
    let top = a + (b - a) * tx;
    let bottom = c + (d - c) * tx;
    top + (bottom - top) * ty
}

/// Fold frame `index`'s gathered level-0 planes into the layer, with its
/// band-0 cell energies `e0` (the depth measurement's). A no-op when off.
pub(super) fn add(planes: &[&[f32]], e0: &[f32]) {
    let mut guard = layer();
    let Some(l) = guard.as_mut() else { return };
    let (w, h) = (l.w, l.h);
    let (cw, ch) = (w / CELL, h / CELL);
    if e0.len() != cw * ch || planes.len() != l.planes || l.device {
        return;
    }
    let cells = cell_weights(e0, cw, ch, l.settings.power);
    if l.num.is_empty() {
        l.num = (0..l.planes).map(|_| vec![0f32; w * h]).collect();
        l.den = vec![0f32; w * h];
        l.weights = vec![0f32; w * h];
    }
    l.weights
        .par_chunks_mut(w)
        .enumerate()
        .for_each(|(y, row)| {
            for (x, v) in row.iter_mut().enumerate() {
                *v = weight_at(&cells, cw, ch, x, y);
            }
        });
    let weights = &l.weights;
    l.den
        .par_iter_mut()
        .zip(weights.par_iter())
        .for_each(|(d, wt)| *d += *wt);
    for (num, plane) in l.num.iter_mut().zip(planes) {
        num.par_iter_mut()
            .zip(weights.par_iter())
            .zip(plane.par_iter())
            .for_each(|((n, wt), x)| *n += *wt * *x);
    }
    l.frames += 1;
}

/// The device accumulates the layer ([`set_totals`] then brings the
/// totals): host adds are refused from now on.
pub(super) fn on_device() {
    if let Some(l) = layer().as_mut() {
        l.device = true;
    }
}

/// The device's totals: `planes` numerators then the denominator.
pub(super) fn set_totals(num: Vec<Vec<f32>>, den: Vec<f32>, frames: usize) {
    if let Some(l) = layer().as_mut() {
        l.num = num;
        l.den = den;
        l.frames = frames;
    }
}

/// The local body level of the luma `y` (`w x h`): per [`BODY_BLOCK`] block
/// its median, the largest over each block's 3 x 3 neighbourhood, read
/// bilinearly between block centres; never below `floor`.
fn body_level(y: &[f32], w: usize, h: usize) -> (Vec<f32>, f32) {
    let (bw, bh) = (w.div_ceil(BODY_BLOCK), h.div_ceil(BODY_BLOCK));
    let med: Vec<f32> = (0..bw * bh)
        .into_par_iter()
        .map(|b| {
            let (bx, by) = (b % bw * BODY_BLOCK, b / bw * BODY_BLOCK);
            let mut v: Vec<f32> = (by..(by + BODY_BLOCK).min(h))
                .flat_map(|yy| {
                    y[yy * w + bx..yy * w + (bx + BODY_BLOCK).min(w)]
                        .iter()
                        .copied()
                })
                .filter(|v| v.is_finite())
                .collect();
            if v.is_empty() {
                return 0.0;
            }
            let k = v.len() / 2;
            *v.select_nth_unstable_by(k, f32::total_cmp).1
        })
        .collect();
    // The subject's level: the median of the brighter 40 % of blocks.
    let mut sorted = med.clone();
    sorted.sort_by(f32::total_cmp);
    let upper = &sorted[sorted.len() * 6 / 10..];
    let subject = upper.get(upper.len() / 2).copied().unwrap_or(0.0).max(0.0);
    let floor = 0.5 * subject;
    let grown: Vec<f32> = (0..bw * bh)
        .map(|b| {
            let (bx, by) = ((b % bw) as isize, (b / bw) as isize);
            let mut m = f32::NEG_INFINITY;
            for dy in -1..=1 {
                for dx in -1..=1 {
                    let (x, yy) = (bx + dx, by + dy);
                    if x >= 0 && yy >= 0 && x < bw as isize && yy < bh as isize {
                        m = m.max(med[yy as usize * bw + x as usize]);
                    }
                }
            }
            m.max(floor)
        })
        .collect();
    let half = BODY_BLOCK as f32 / 2.0;
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(yy, row)| {
        let fy = ((yy as f32 + 0.5 - half) / BODY_BLOCK as f32).clamp(0.0, (bh - 1) as f32);
        let y0 = fy as usize;
        let y1 = (y0 + 1).min(bh - 1);
        let ty = fy - y0 as f32;
        for (x, v) in row.iter_mut().enumerate() {
            let fx = ((x as f32 + 0.5 - half) / BODY_BLOCK as f32).clamp(0.0, (bw - 1) as f32);
            let x0 = fx as usize;
            let x1 = (x0 + 1).min(bw - 1);
            let tx = fx - x0 as f32;
            let g = &grown;
            let top = g[y0 * bw + x0] + (g[y0 * bw + x1] - g[y0 * bw + x0]) * tx;
            let bottom = g[y1 * bw + x0] + (g[y1 * bw + x1] - g[y1 * bw + x0]) * tx;
            *v = top + (bottom - top) * ty;
        }
    });
    (out, subject)
}

/// Separable square max filter of radius `r`.
fn max_filter(v: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    if r == 0 {
        return v.to_vec();
    }
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let src = &v[y * w..(y + 1) * w];
        for (x, o) in row.iter_mut().enumerate() {
            let (a, b) = (x.saturating_sub(r), (x + r).min(w - 1));
            *o = src[a..=b].iter().copied().fold(0f32, f32::max);
        }
    });
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let (a, b) = (y.saturating_sub(r), (y + r).min(h - 1));
        for (x, o) in row.iter_mut().enumerate() {
            let mut m = 0f32;
            for yy in a..=b {
                m = m.max(tmp[yy * w + x]);
            }
            *o = m;
        }
    });
    out
}

/// Separable box mean of radius `r` (edge-normalised); exact zeros stay zero.
fn box_filter(v: &[f32], w: usize, h: usize, r: usize) -> Vec<f32> {
    if r == 0 {
        return v.to_vec();
    }
    let mut tmp = vec![0f32; w * h];
    tmp.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let src = &v[y * w..(y + 1) * w];
        for (x, o) in row.iter_mut().enumerate() {
            let (a, b) = (x.saturating_sub(r), (x + r).min(w - 1));
            let s: f32 = src[a..=b].iter().sum();
            *o = s / (b - a + 1) as f32;
        }
    });
    let mut out = vec![0f32; w * h];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        let (a, b) = (y.saturating_sub(r), (y + r).min(h - 1));
        for (x, o) in row.iter_mut().enumerate() {
            let mut s = 0f32;
            for yy in a..=b {
                s += tmp[yy * w + x];
            }
            *o = s / (b - a + 1) as f32;
        }
    });
    out
}

/// Experiment hook: `STREHL_GLINT_LAYER_DUMP=<prefix>` writes the mask and
/// the layer's green as raw f32 (`<prefix>-mask.f32`, `<prefix>-g.f32`) with
/// `<prefix>.json`.
pub(super) const DUMP_ENV: &str = "STREHL_GLINT_LAYER_DUMP";

/// The finished layer and its mask, from [`prepare`] to [`apply_rgb`].
struct Ready {
    w: usize,
    h: usize,
    /// The layer's value per folded plane (raw units, as the merged planes).
    g: Vec<Vec<f32>>,
    /// The mask, plane grid.
    mask: Vec<f32>,
    /// The glints' cores (grown 1 px), where the layer is taken whole;
    /// elsewhere under the mask the ring's rule ([`Settings::ring_min`]).
    core: Vec<f32>,
    ring_min: bool,
}

static READY: Mutex<Option<Ready>> = Mutex::new(None);

fn ready() -> std::sync::MutexGuard<'static, Option<Ready>> {
    READY.lock().unwrap_or_else(|e| e.into_inner())
}

/// Forget any finished layer (a render that starts, with or without it).
pub(super) fn reset() {
    *ready() = None;
}

/// Finish the layer from the totals and measure its mask on the election's
/// planes (`w x h` each, the fold's; planes 1 and 2 are the two green sites).
/// The planes are not changed: the optical restoration measures and filters
/// the election as it would without the layer, and [`apply_rgb`] blends the
/// layer into its result. A no-op when off.
pub(super) fn prepare(planes: &[Vec<f32>], w: usize, h: usize) -> Result<()> {
    let Some(l) = layer().take() else {
        return Ok(());
    };
    let t0 = Instant::now();
    ensure!(
        l.w == w && l.h == h && planes.len() == l.planes,
        "glint layer: {} planes of {} x {} for {} of {w} x {h}",
        l.planes,
        l.w,
        l.h,
        planes.len()
    );
    if l.frames == 0 || l.num.is_empty() {
        eprintln!("glint layer     : no frame was added; the picture is the election's");
        return Ok(());
    }
    let n = w * h;
    // The layer's value per plane, where any weight arrived.
    let g: Vec<Vec<f32>> = l
        .num
        .par_iter()
        .map(|num| {
            num.iter()
                .zip(&l.den)
                .map(|(a, d)| if *d > 0.0 { *a / *d } else { 0.0 })
                .collect()
        })
        .collect();
    let ye: Vec<f32> = (0..n)
        .into_par_iter()
        .map(|i| 0.5 * (planes[1][i] + planes[2][i]))
        .collect();
    let yg: Vec<f32> = (0..n)
        .into_par_iter()
        .map(|i| 0.5 * (g[1][i] + g[2][i]))
        .collect();
    let (body, subject) = body_level(&ye, w, h);
    let s = l.settings;
    let lo = 0.5 * s.core;
    let core: Vec<f32> = (0..n)
        .into_par_iter()
        .map(|i| {
            if l.den[i] <= 0.0 || body[i] <= 0.0 {
                return 0.0;
            }
            let r = ye[i].max(yg[i]) / body[i];
            ((r - lo) / (s.core - lo)).clamp(0.0, 1.0)
        })
        .collect();
    let cores = core.iter().filter(|v| **v >= 1.0).count();
    let grown = max_filter(&core, w, h, s.radius);
    let mut mask = box_filter(&grown, w, h, s.radius / 2);
    // No weight arrived: nothing to blend.
    mask.par_iter_mut()
        .zip(l.den.par_iter())
        .for_each(|(m, d)| {
            if *d <= 0.0 {
                *m = 0.0;
            }
        });
    let touched = mask.iter().filter(|m| **m > 0.0).count();
    if let Ok(prefix) = std::env::var(DUMP_ENV)
        && !prefix.trim().is_empty()
    {
        let bytes = |v: &[f32]| v.iter().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>();
        std::fs::write(format!("{prefix}-mask.f32"), bytes(&mask))?;
        std::fs::write(format!("{prefix}-g.f32"), bytes(&yg))?;
        std::fs::write(
            format!("{prefix}.json"),
            format!(
                "{{\"w\":{w},\"h\":{h},\"subject\":{subject},\"frames\":{}}}",
                l.frames
            ),
        )?;
    }
    eprintln!(
        "glint layer     : {} frames; {cores} core samples (at least {} x the body level), \
         {:.2} % of the picture to be blended ({touched} samples), subject level {subject:.1}; {:.1} s",
        l.frames,
        s.core,
        100.0 * touched as f64 / n as f64,
        t0.elapsed().as_secs_f64()
    );
    let core = max_filter(&core, w, h, 1);
    *ready() = Some(Ready {
        w,
        h,
        g,
        mask,
        core,
        ring_min: s.ring_min,
    });
    Ok(())
}

/// Blend the finished layer into the full-resolution interleaved picture
/// (`rgb`, `2 gw x 2 gh x 3`, [`colour_carry::interleave`]'s layout), after
/// the restoration and the chroma smoothing: each sample becomes
/// `p + m (norm(plane, G) - p)` where the mask `m` of its quad is positive,
/// and keeps its bits elsewhere. `norm` puts a folded plane's raw value on the
/// picture's scale, as the picture's own planes were. A no-op when off.
pub(super) fn apply_rgb(
    rgb: &mut [f32],
    gw: usize,
    gh: usize,
    norm: impl Fn(usize, f32) -> f32 + Sync,
) -> Result<()> {
    let Some(r) = ready().take() else {
        return Ok(());
    };
    ensure!(
        r.w == gw && r.h == gh && rgb.len() == 4 * gw * gh * 3 && r.g.len() == colour_carry::PLANES,
        "glint layer: a layer of {} x {} for a picture of {gw} x {gh}",
        r.w,
        r.h
    );
    let mw = 2 * gw;
    let table: [[usize; 3]; 4] = std::array::from_fn(|s| {
        let (dx, dy) = BAND_PLANE_OFFSETS[s];
        std::array::from_fn(|c| colour_carry::plane_of(dx, dy, c))
    });
    rgb.par_chunks_mut(mw * 3).enumerate().for_each(|(y, row)| {
        let (py, dy) = (y / 2, y % 2);
        for x in 0..mw {
            let (px, dx) = (x / 2, x % 2);
            let i = py * gw + px;
            let m = r.mask[i];
            if m <= 0.0 {
                continue;
            }
            let site = BAND_PLANE_OFFSETS
                .iter()
                .position(|&o| o == (dx, dy))
                .expect("quad site");
            let k = r.core[i];
            for c in 0..3 {
                let plane = table[site][c];
                let gv = norm(plane, r.g[plane][i]);
                // In the ring the layer may only take light away (the
                // election's disc), never add it.
                let gv = if r.ring_min && k < 1.0 {
                    k * gv + (1.0 - k) * gv.min(row[3 * x + c])
                } else {
                    gv
                };
                let p = &mut row[3 * x + c];
                *p += m * (gv - *p);
            }
        }
    });
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The finished layer is one static: the tests that set it take turns.
    static READY_TESTS: Mutex<()> = Mutex::new(());

    #[test]
    fn cell_weights_sum_the_neighbourhood_then_take_the_power() {
        // 3 x 2 cells; the centre-top cell's clamped 3 x 3 sum.
        let e = [1.0f32, 2.0, 3.0, 4.0, 5.0, 6.0];
        let w1 = cell_weights(&e, 3, 2, 1);
        // cell (0, 1): rows 0, 0, 1 (clamped) x columns 0, 1, 2
        let s = 2.0 * (1.0 + 2.0 + 3.0) + (4.0 + 5.0 + 6.0);
        assert_eq!(w1[1], s * SCALE);
        let w2 = cell_weights(&e, 3, 2, 2);
        assert_eq!(w2[1], (s * SCALE) * (s * SCALE));
        // the cap
        let big = [1.0e20f32; 6];
        assert!(cell_weights(&big, 3, 2, 4).iter().all(|v| *v == W_MAX));
    }

    #[test]
    fn weight_at_cell_centres_is_the_cell_and_between_is_linear() {
        let cells = [1.0f32, 3.0, 5.0, 7.0];
        let (cw, ch) = (2, 2);
        // centres at 3.5 and 11.5: pixels 3/4 straddle the first centre
        assert_eq!(weight_at(&cells, cw, ch, 0, 0), 1.0);
        assert_eq!(weight_at(&cells, cw, ch, 15, 15), 7.0);
        // halfway between the two top cells (x 7.5) on the top row
        let a = weight_at(&cells, cw, ch, 7, 0);
        let b = weight_at(&cells, cw, ch, 8, 0);
        assert!(a > 1.0 && a < 2.0 && b > 2.0 && b < 3.0, "{a} {b}");
    }

    #[test]
    fn filters_keep_exact_zeros_and_grow_by_the_radius() {
        let (w, h) = (9, 7);
        let mut v = vec![0f32; w * h];
        v[3 * w + 4] = 1.0;
        let g = max_filter(&v, w, h, 2);
        for y in 0..h {
            for x in 0..w {
                let inside = x.abs_diff(4) <= 2 && y.abs_diff(3) <= 2;
                assert_eq!(g[y * w + x], if inside { 1.0 } else { 0.0 }, "{x} {y}");
            }
        }
        let b = box_filter(&g, w, h, 1);
        assert_eq!(b[0], 0.0);
        assert_eq!(b[3 * w + 4], 1.0);
    }

    #[test]
    fn apply_rgb_changes_only_samples_under_the_mask() {
        let _turn = READY_TESTS.lock().unwrap_or_else(|e| e.into_inner());
        let (gw, gh) = (4, 3);
        let n = gw * gh;
        let mut mask = vec![0f32; n];
        mask[5] = 0.5;
        let g: Vec<Vec<f32>> = (0..colour_carry::PLANES)
            .map(|p| vec![10.0 + p as f32; n])
            .collect();
        *ready() = Some(Ready {
            w: gw,
            h: gh,
            g,
            mask,
            core: vec![1.0; n],
            ring_min: true,
        });
        let base: Vec<f32> = (0..4 * n * 3).map(|i| i as f32 * 0.25).collect();
        let mut rgb = base.clone();
        apply_rgb(&mut rgb, gw, gh, |_, v| v).unwrap();
        let mw = 2 * gw;
        for y in 0..2 * gh {
            for x in 0..mw {
                let i = (y / 2) * gw + x / 2;
                for c in 0..3 {
                    let k = (y * mw + x) * 3 + c;
                    if i == 5 {
                        let plane = colour_carry::plane_of(x % 2, y % 2, c);
                        let want = base[k] + 0.5 * ((10.0 + plane as f32) - base[k]);
                        assert_eq!(rgb[k], want);
                    } else {
                        assert_eq!(rgb[k].to_bits(), base[k].to_bits());
                    }
                }
            }
        }
        // taken: a second call is a no-op
        let before = rgb.clone();
        apply_rgb(&mut rgb, gw, gh, |_, v| v).unwrap();
        assert_eq!(rgb, before);
    }

    #[test]
    fn the_ring_only_takes_light_away() {
        let _turn = READY_TESTS.lock().unwrap_or_else(|e| e.into_inner());
        let (gw, gh) = (2, 1);
        let n = gw * gh;
        // layer 10 everywhere; mask 1; no core: each sample becomes min(layer, picture)
        let g: Vec<Vec<f32>> = (0..colour_carry::PLANES).map(|_| vec![10.0; n]).collect();
        *ready() = Some(Ready {
            w: gw,
            h: gh,
            g,
            mask: vec![1.0; n],
            core: vec![0.0; n],
            ring_min: true,
        });
        let base: Vec<f32> = (0..4 * n * 3)
            .map(|i| if i % 2 == 0 { 5.0 } else { 20.0 })
            .collect();
        let mut rgb = base.clone();
        apply_rgb(&mut rgb, gw, gh, |_, v| v).unwrap();
        for (o, b) in rgb.iter().zip(&base) {
            assert_eq!(*o, b.min(10.0));
        }
    }
}

//! Relief (finish.md D4): a local Laplacian step in the finish, optional and
//! off by default (owner, 2026-12-15: "an option in Develop ... it's a
//! tradeoff").
//!
//! What it does. On the log2 luminance of the samples the finish develops
//! (the master after the neighbourhood stage), a local Laplacian filter
//! (Paris, Hasinoff and Kautz 2011, in the sampled form of Aubry et al. 2014)
//! keeps variations under one stop at every scale and compresses larger
//! steps by `beta`; the residual follows the same law about the subject's
//! median level. Its result is a gain per pixel. One exposure factor on that
//! gain then holds the subject's mean shown light (below), and the gain
//! multiplies the samples before the per-pixel development, in the preview
//! and in every export, SDR and HDR.
//!
//! The reference is lane screen-rest's matched picture (`d4match.py`, built on
//! the research round's `llf.py`), which the owner was shown: sigma 1 stop,
//! alpha 1, beta 0.6, sample levels every stop, levels to the coarsest,
//! the pyramids normalised by the matte, the residual remapped about the
//! matte's median, then the exposure matched. Strength 1.00 is beta 0.6.
//!
//! The matte is what today's picture shows: a pixel whose shown light (the
//! SDR view's display-linear luminance, BT.709, with Relief off) is over
//! [`MATTE_LIGHT`] and whose norm is positive. Outside it the gain is exactly
//! 1, so every pixel today's picture shows at or near black keeps its value
//! bit for bit: the ground cannot be lifted.
//!
//! What is held: the mean shown light over the brighter half of the matte
//! (today's light at or over the matte's median), on a lattice of the whole
//! photograph, equals today's to [`HOLD_TOLERANCE`].
//!
//! Two departures from the reference, both for the picture: the gain eases
//! in over the matte's first [`EDGE_STOPS`] stops instead of starting at
//! once, and the hold is over the subject's brighter half instead of a crop.
//!
//! The field depends on the photograph and the whole recipe (the matte and
//! the hold read the development), so it is built once per (photograph,
//! recipe, strength) and remembered.
use crate::{DevelopmentRecipe, LinearImage, gamut::GamutKnee, image::srgb_decode, recipe::luma};
use anyhow::{Result, ensure};
use rayon::prelude::*;
use serde::Serialize;
use std::sync::{
    Arc, Mutex,
    atomic::{AtomicBool, AtomicU64, Ordering},
};

/// The control's range. 0 is off; 1 is the look the owner was shown.
pub const RELIEF_RANGE: std::ops::RangeInclusive<f32> = 0.0..=RELIEF_MAX;
/// The largest strength the control offers: beta 0.5, where the research
/// round's judgement put the start of a processed look.
pub const RELIEF_MAX: f32 = 1.25;
/// The strength the owner was shown (beta 0.6).
pub const RELIEF_REFERENCE: f32 = 1.0;
/// Detail under this many stops keeps its contrast at every scale.
const SIGMA: f32 = 1.0;
/// Sample levels every this many stops.
const STEP: f32 = 1.0;
/// Display-linear luminance over which today's picture shows a pixel.
pub const MATTE_LIGHT: f32 = 1e-3;
/// The matte's edge: the gain eases in over this many stops of shown light
/// above [`MATTE_LIGHT`], so the faintest tones (a silhouette's soft rim, the
/// velvet between scales) keep their order and no outline is cut at the
/// threshold. The reference's matte was hard (weight 1 at once): it cut a
/// lifted outline round the silhouette and blotches in black velvet.
pub const EDGE_STOPS: f32 = 2.0;
/// The hold's tolerance on the ratio of mean shown light.
pub const HOLD_TOLERANCE: f64 = 1e-3;
/// About this many lattice points for the pivot and the hold.
const LATTICE_POINTS: f64 = 1.0e6;

/// The filter's `beta` at a control strength: 1 at 0, 0.6 at 1.
pub fn relief_beta(strength: f32) -> f32 {
    1.0 - 0.4 * strength
}

/// Relief's own file beside a photograph's edits (rule 56): the recipe file
/// is read strictly by every build, so a new field there would make an older
/// build refuse the edits. Unknown fields are ignored here, so a later field
/// cannot make this build refuse the file. Written only while Relief is on.
#[derive(Clone, Debug, PartialEq, Serialize, serde::Deserialize)]
pub struct ReliefFile {
    pub format: u32,
    pub relief: f32,
}

/// The format [`ReliefFile`] is written in.
pub const RELIEF_FORMAT: u32 = 1;

impl ReliefFile {
    pub fn new(relief: f32) -> Self {
        Self {
            format: RELIEF_FORMAT,
            relief,
        }
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.format == RELIEF_FORMAT,
            "Relief in format {} is newer than this build",
            self.format
        );
        crate::recipe::bounded(
            self.relief,
            *RELIEF_RANGE.start(),
            *RELIEF_RANGE.end(),
            "relief",
        )
    }
}

/// Relief's file beside `recipe_file`: `<name>.strehl-relief.json` beside
/// `<name>.strehl-edits.json`, else `<recipe>.relief` (beside a saved
/// version's payload or a recovery record, which are scanned for `*.json`).
pub fn relief_path(recipe_file: &std::path::Path) -> std::path::PathBuf {
    let name = recipe_file
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    match name.strip_suffix(".strehl-edits.json") {
        Some(stem) => recipe_file.with_file_name(format!("{stem}.strehl-relief.json")),
        None => recipe_file.with_extension("relief"),
    }
}

/// What one field holds, for reports and tests.
#[derive(Clone, Copy, Debug, PartialEq, Serialize)]
pub struct ReliefReport {
    pub strength: f32,
    pub beta: f32,
    /// The matte's median log2 norm (lattice).
    pub pivot_log2: f32,
    /// The exposure factor that holds the subject's mean shown light.
    pub exposure: f32,
    /// Matte pixels in the photograph.
    pub subject_pixels: u64,
    /// Pyramid levels and sample levels.
    pub levels: u32,
    pub samples: u32,
    /// Mean shown light over the matte's lattice: today, and with Relief.
    pub held_light_today: f64,
    pub held_light_relief: f64,
    pub hold_iterations: u32,
}

/// The gain of one photograph under one recipe: 1 outside the matte.
pub(crate) struct ReliefField {
    pub width: u32,
    pub height: u32,
    pub gain: Vec<f32>,
    pub report: ReliefReport,
}

impl ReliefField {
    #[inline]
    pub(crate) fn at(&self, x: u32, y: u32) -> f32 {
        debug_assert!(x < self.width && y < self.height);
        self.gain[y as usize * self.width as usize + x as usize]
    }

    /// Multiply interleaved RGB samples of the whole photograph.
    pub(crate) fn apply(&self, pixels: &mut [f32]) {
        pixels
            .par_chunks_mut(3)
            .zip(self.gain.par_iter())
            .for_each(|(p, &g)| {
                if g != 1.0 {
                    for v in p {
                        *v *= g;
                    }
                }
            });
    }
}

/// Fields built since start, for the "off enters nothing" test.
static BUILDS: AtomicU64 = AtomicU64::new(0);

#[doc(hidden)]
pub fn relief_builds() -> u64 {
    BUILDS.load(Ordering::Relaxed)
}

type Slot = Arc<Mutex<Option<Arc<ReliefField>>>>;
/// Remembered fields, newest last. A full-size field is 4 bytes a pixel;
/// three entries hold the Develop view's overview, its photograph and one
/// spare.
static FIELDS: Mutex<Vec<(u64, Slot)>> = Mutex::new(Vec::new());
const REMEMBERED: usize = 3;

fn fingerprint(image: &LinearImage, recipe: &DevelopmentRecipe) -> u64 {
    let mut h = crate::gamut::image_key(image);
    let mut mix = |bytes: &[u8]| {
        for b in bytes {
            h ^= u64::from(*b);
            h = h.wrapping_mul(0x0100_0000_01b3);
        }
    };
    // The recipe file's bytes (Relief and the dots are never in them), the
    // dots, and the strength.
    mix(&serde_json::to_vec(recipe).unwrap_or_default());
    mix(&serde_json::to_vec(&recipe.ground_spots).unwrap_or_default());
    mix(&recipe.relief.to_bits().to_le_bytes());
    h
}

/// The field for `image` under `recipe`, or `None` when Relief is off (no
/// work at all). `staged` may give the samples after the neighbourhood
/// stage when the caller already has them.
pub(crate) fn field(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    staged: Option<&LinearImage>,
    cancel: &AtomicBool,
) -> Result<Option<Arc<ReliefField>>> {
    if recipe.relief <= 0.0 {
        return Ok(None);
    }
    let key = fingerprint(image, recipe);
    let slot = {
        let mut fields = FIELDS.lock().unwrap_or_else(|e| e.into_inner());
        match fields.iter().position(|(k, _)| *k == key) {
            Some(i) => {
                let entry = fields.remove(i);
                let slot = entry.1.clone();
                fields.push(entry);
                slot
            }
            None => {
                if fields.len() >= REMEMBERED {
                    fields.remove(0);
                }
                let slot: Slot = Arc::new(Mutex::new(None));
                fields.push((key, slot.clone()));
                slot
            }
        }
    };
    // One builder per field; others wait for it, and build themselves only
    // if it was cancelled.
    let mut held = slot.lock().unwrap_or_else(|e| e.into_inner());
    if let Some(field) = held.as_ref() {
        return Ok(Some(field.clone()));
    }
    let built = Arc::new(build(image, recipe, staged, cancel)?);
    *held = Some(built.clone());
    Ok(Some(built))
}

/// The field's report and gain, for evidence tools.
#[doc(hidden)]
pub fn relief_gain(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
) -> Result<Option<(ReliefReport, Vec<f32>)>> {
    Ok(field(image, recipe, None, &AtomicBool::new(false))?.map(|f| (f.report, f.gain.clone())))
}

/// The operator alone on a log2 luminance plane and its matte, for checks
/// against the research round's `llf.py`.
#[doc(hidden)]
pub fn relief_llf(
    width: usize,
    height: usize,
    l: Vec<f32>,
    matte: &[bool],
    beta: f32,
    pivot: f32,
) -> Result<Vec<f32>> {
    ensure!(l.len() == width * height && matte.len() == l.len());
    let mut report = ReliefReport {
        strength: 0.0,
        beta,
        pivot_log2: pivot,
        exposure: 1.0,
        subject_pixels: 0,
        levels: 0,
        samples: 0,
        held_light_today: 0.0,
        held_light_relief: 0.0,
        hold_iterations: 0,
    };
    Ok(llf(
        &Plane::new(width, height, l),
        matte,
        beta,
        pivot,
        &AtomicBool::new(false),
        &mut report,
    )?
    .data)
}

/// The norm the placement uses: luminance, floored at blue's weight times
/// the largest channel.
#[inline]
fn norm(v: [f32; 3]) -> f32 {
    luma(v).max(0.0722 * v[0].max(v[1]).max(v[2]))
}

/// The light today's SDR view shows for a sample: display-linear BT.709
/// luminance after the whole finish.
#[inline]
fn shown_light(
    image: &LinearImage,
    raw: [f32; 3],
    uv: [f32; 2],
    recipe: &crate::PreparedRecipe<'_>,
    knee: &GamutKnee,
) -> f32 {
    luma(image.display_sample(raw, uv, recipe, knee).map(srgb_decode))
}

/// The gain's weight at today's shown light: 0 at or under the matte's
/// light, rising smoothly to 1 [`EDGE_STOPS`] above it.
#[inline]
fn edge_weight(light: f32) -> f32 {
    if light <= MATTE_LIGHT {
        return 0.0;
    }
    let t = ((light / MATTE_LIGHT).log2() / EDGE_STOPS).clamp(0.0, 1.0);
    // Never 0 inside the matte: the smallest weight a matte pixel takes.
    (t * t * (3.0 - 2.0 * t)).max(f32::MIN_POSITIVE)
}

fn cancelled(cancel: &AtomicBool) -> Result<()> {
    ensure!(!cancel.load(Ordering::Relaxed), "Relief cancelled");
    Ok(())
}

fn build(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    staged: Option<&LinearImage>,
    cancel: &AtomicBool,
) -> Result<ReliefField> {
    BUILDS.fetch_add(1, Ordering::Relaxed);
    let strength = recipe.relief;
    crate::recipe::bounded(
        strength,
        *RELIEF_RANGE.start(),
        *RELIEF_RANGE.end(),
        "relief",
    )?;
    let beta = relief_beta(strength);
    let mut base = recipe.clone();
    base.relief = 0.0;
    let own;
    let src = match staged {
        Some(s) => s,
        None => match image.with_neighbourhood(&base) {
            Some(s) => {
                own = s;
                &own
            }
            None => image,
        },
    };
    cancelled(cancel)?;
    let pixel_recipe = base.without_neighbourhood();
    let prepared = pixel_recipe.prepare();
    let knee = image.srgb_knee();
    let (w, h) = (image.width as usize, image.height as usize);
    // The log norm, the matte and its edge ramp.
    let mut l = vec![0.0f32; w * h];
    let mut ramp = vec![0.0f32; w * h];
    l.par_chunks_mut(w)
        .zip(ramp.par_chunks_mut(w))
        .enumerate()
        .for_each(|(y, (lrow, rrow))| {
            for x in 0..w {
                let (raw, uv) = src.raw_uv(y * w + x);
                let n = norm(raw);
                lrow[x] = n.max(1e-9).log2();
                if n > 0.0 {
                    let light = shown_light(src, raw, uv, &prepared, &knee);
                    rrow[x] = edge_weight(light);
                }
            }
        });
    let matte: Vec<bool> = ramp.par_iter().map(|r| *r > 0.0).collect();
    cancelled(cancel)?;
    let step = ((w as f64 * h as f64 / LATTICE_POINTS).sqrt().ceil() as usize).max(1);
    let lattice: Vec<usize> = (0..h)
        .step_by(step)
        .flat_map(|y| (0..w).step_by(step).map(move |x| y * w + x))
        .filter(|&i| matte[i])
        .collect();
    let subject_pixels = matte.iter().filter(|m| **m).count() as u64;
    let mut report = ReliefReport {
        strength,
        beta,
        pivot_log2: 0.0,
        exposure: 1.0,
        subject_pixels,
        levels: 0,
        samples: 0,
        held_light_today: 0.0,
        held_light_relief: 0.0,
        hold_iterations: 0,
    };
    if lattice.is_empty() {
        return Ok(ReliefField {
            width: image.width,
            height: image.height,
            gain: vec![1.0; w * h],
            report,
        });
    }
    let mut levels_at: Vec<f32> = lattice.iter().map(|&i| l[i]).collect();
    let mid = levels_at.len() / 2;
    let pivot = *levels_at.select_nth_unstable_by(mid, f32::total_cmp).1;
    report.pivot_log2 = pivot;
    let filtered = llf(
        &Plane::new(w, h, l.clone()),
        &matte,
        beta,
        pivot,
        cancel,
        &mut report,
    )?;
    // The gain before the hold, on the matte only.
    let mut gain: Vec<f32> = filtered
        .data
        .par_iter()
        .zip(l.par_iter())
        .zip(matte.par_iter())
        .map(|((o, l), m)| if *m { (o - l).exp2() } else { 1.0 })
        .collect();
    // The gain at exposure `k`, eased in over the matte's first stops.
    let eased = |g: f32, k: f32, r: f32| {
        if r >= 1.0 { g * k } else { (g * k).powf(r) }
    };
    drop(l);
    drop(filtered);
    cancelled(cancel)?;
    // The hold: one exposure factor so the mean shown light over the
    // matte's lattice is today's.
    // Held over the brighter half of the subject (today's light at or over
    // its median): the light the picture is seen by keeps its level, and
    // the darks rise. Holding the whole subject's mean instead put the
    // harlequin's orange 0.20 stops under the approved picture (0.16 here)
    // and the scarab's crop further from it too (lane relief's record).
    let held: Vec<usize> = {
        let lights: Vec<f32> = lattice
            .par_iter()
            .map(|&i| {
                let (raw, uv) = src.raw_uv(i);
                shown_light(src, raw, uv, &prepared, &knee)
            })
            .collect();
        let mut sorted = lights.clone();
        let mid = sorted.len() / 2;
        let median = *sorted.select_nth_unstable_by(mid, f32::total_cmp).1;
        lattice
            .iter()
            .zip(&lights)
            .filter(|(_, l)| **l >= median)
            .map(|(i, _)| *i)
            .collect()
    };
    let lattice = held;
    let mean_light = |k: f32| -> f64 {
        lattice
            .par_iter()
            .map(|&i| {
                let (raw, uv) = src.raw_uv(i);
                let g = eased(gain[i], k, ramp[i]);
                f64::from(shown_light(src, raw.map(|v| v * g), uv, &prepared, &knee))
            })
            .sum::<f64>()
            / lattice.len() as f64
    };
    let target = lattice
        .par_iter()
        .map(|&i| {
            let (raw, uv) = src.raw_uv(i);
            f64::from(shown_light(src, raw, uv, &prepared, &knee))
        })
        .sum::<f64>()
        / lattice.len() as f64;
    report.held_light_today = target;
    let mut k = 1.0f64;
    let mut light = mean_light(1.0);
    if target > 0.0 && light > 0.0 {
        let (mut lk_prev, mut r_prev) = (0.0f64, (light / target).ln());
        let mut lk = (target / light).ln();
        for iteration in 1..=12 {
            cancelled(cancel)?;
            light = mean_light(lk.exp() as f32);
            report.hold_iterations = iteration;
            let r = (light / target).ln();
            if r.abs() < HOLD_TOLERANCE || (r - r_prev).abs() < 1e-12 {
                k = lk.exp();
                break;
            }
            let next = lk - r * (lk - lk_prev) / (r - r_prev);
            (lk_prev, r_prev, lk) = (lk, r, next.clamp(-8.0, 8.0));
            k = lk.exp();
        }
    }
    report.exposure = k as f32;
    report.held_light_relief = light;
    let k = k as f32;
    gain.par_iter_mut().zip(ramp.par_iter()).for_each(|(g, r)| {
        if *r > 0.0 {
            *g = eased(*g, k, *r);
        }
    });
    Ok(ReliefField {
        width: image.width,
        height: image.height,
        gain,
        report,
    })
}

/// A single-channel image, row major.
#[derive(Clone, Debug)]
pub(crate) struct Plane {
    pub w: usize,
    pub h: usize,
    pub data: Vec<f32>,
}

impl Plane {
    pub(crate) fn new(w: usize, h: usize, data: Vec<f32>) -> Self {
        debug_assert_eq!(data.len(), w * h);
        Self { w, h, data }
    }
}

const K: [f32; 5] = [1.0 / 16.0, 4.0 / 16.0, 6.0 / 16.0, 4.0 / 16.0, 1.0 / 16.0];

#[inline]
fn clamp_index(i: isize, n: usize) -> usize {
    i.clamp(0, n as isize - 1) as usize
}

/// The 5-tap binomial blur with edges repeated, kept at even rows and
/// columns.
fn down(a: &Plane) -> Plane {
    let (w2, h2) = (a.w.div_ceil(2), a.h.div_ceil(2));
    let mut tmp = vec![0.0f32; h2 * a.w];
    tmp.par_chunks_mut(a.w).enumerate().for_each(|(i, row)| {
        for (u, k) in K.iter().enumerate() {
            let s = clamp_index(2 * i as isize + u as isize - 2, a.h);
            let src = &a.data[s * a.w..(s + 1) * a.w];
            for (o, v) in row.iter_mut().zip(src) {
                *o += k * v;
            }
        }
    });
    let mut out = vec![0.0f32; h2 * w2];
    out.par_chunks_mut(w2).enumerate().for_each(|(i, row)| {
        let src = &tmp[i * a.w..(i + 1) * a.w];
        for (j, o) in row.iter_mut().enumerate() {
            let mut acc = 0.0f32;
            for (v, k) in K.iter().enumerate() {
                acc += k * src[clamp_index(2 * j as isize + v as isize - 2, a.w)];
            }
            *o = acc;
        }
    });
    Plane::new(w2, h2, out)
}

/// The taps of the zero-stuffed 5-tap upsampling onto `n` samples, each
/// normalised by the same filter on the stuffing mask: (source, weight).
fn up_taps(n: usize) -> Vec<[(usize, f32); 3]> {
    (0..n)
        .map(|y| {
            let mut taps = [(0usize, 0.0f32); 3];
            let mut count = 0;
            let mut sum = 0.0f32;
            for (u, k) in K.iter().enumerate() {
                let s = clamp_index(y as isize + u as isize - 2, n);
                if s.is_multiple_of(2) {
                    let src = s / 2;
                    if let Some(t) = taps[..count].iter_mut().find(|t| t.0 == src) {
                        t.1 += k;
                    } else {
                        taps[count] = (src, *k);
                        count += 1;
                    }
                    sum += k;
                }
            }
            for t in &mut taps[..count] {
                t.1 /= sum;
            }
            taps
        })
        .collect()
}

/// Upsample `a` onto `w` x `h` (zero stuffing, the 5-tap blur, normalised).
fn up(a: &Plane, w: usize, h: usize) -> Plane {
    let tx = up_taps(w);
    let ty = up_taps(h);
    let mut tmp = vec![0.0f32; a.h * w];
    tmp.par_chunks_mut(w).enumerate().for_each(|(i, row)| {
        let src = &a.data[i * a.w..(i + 1) * a.w];
        for (o, taps) in row.iter_mut().zip(&tx) {
            let mut acc = 0.0f32;
            for &(s, k) in taps {
                if k != 0.0 {
                    acc += k * src[s];
                }
            }
            *o = acc;
        }
    });
    let mut out = vec![0.0f32; h * w];
    out.par_chunks_mut(w).enumerate().for_each(|(y, row)| {
        for &(s, k) in &ty[y] {
            if k != 0.0 {
                let src = &tmp[s * w..(s + 1) * w];
                for (o, v) in row.iter_mut().zip(src) {
                    *o += k * v;
                }
            }
        }
    });
    Plane::new(w, h, out)
}

#[inline]
fn remap(l: f32, g: f32, beta: f32) -> f32 {
    let d = l - g;
    let a = d.abs();
    if a <= SIGMA {
        g + d
    } else {
        g + d.signum() * (SIGMA + beta * (a - SIGMA))
    }
}

/// The pyramid depth the reference uses: to the coarsest level.
pub(crate) fn pyramid_levels(w: usize, h: usize) -> usize {
    let m = w.min(h).max(1) as f64;
    ((m.log2().floor() as i64) - 1).max(2) as usize
}

/// The matte's smooth extension: the ground takes the subject's levels from
/// coarser normalised levels, so no level sees the ground.
fn fill_ground(l: &Plane, matte: &[bool], levels: usize, cancel: &AtomicBool) -> Result<Plane> {
    let mut g = vec![l.clone()];
    let mut ws = vec![Plane::new(
        l.w,
        l.h,
        matte.iter().map(|&m| if m { 1.0 } else { 0.0 }).collect(),
    )];
    for _ in 0..levels + 1 {
        cancelled(cancel)?;
        let (a, w) = (g.last().unwrap(), ws.last().unwrap());
        let weighted = Plane::new(
            a.w,
            a.h,
            a.data.par_iter().zip(&w.data).map(|(v, w)| v * w).collect(),
        );
        let num = down(&weighted);
        let den = down(w);
        let level = Plane::new(
            num.w,
            num.h,
            num.data
                .par_iter()
                .zip(&den.data)
                .map(|(n, d)| if *d > 1e-6 { n / d.max(1e-6) } else { 0.0 })
                .collect(),
        );
        g.push(level);
        ws.push(den);
    }
    let mut ext = g.pop().unwrap();
    for i in (0..g.len()).rev() {
        let upv = up(&ext, g[i].w, g[i].h);
        let data = if i > 0 {
            g[i].data
                .par_iter()
                .zip(&ws[i].data)
                .zip(&upv.data)
                .map(|((v, w), u)| if *w > 0.05 { *v } else { *u })
                .collect()
        } else {
            l.data
                .par_iter()
                .zip(matte)
                .zip(&upv.data)
                .map(|((v, m), u)| if *m { *v } else { *u })
                .collect()
        };
        ext = Plane::new(g[i].w, g[i].h, data);
    }
    Ok(ext)
}

/// The local Laplacian filter on log2 luminance `l` with the subject
/// `matte`: sigma 1 stop, alpha 1, `beta`, sample levels every stop, the
/// residual remapped about `pivot`. Returns the filtered log2 luminance.
pub(crate) fn llf(
    l: &Plane,
    matte: &[bool],
    beta: f32,
    pivot: f32,
    cancel: &AtomicBool,
    report: &mut ReliefReport,
) -> Result<Plane> {
    let levels = pyramid_levels(l.w, l.h);
    let l_in = fill_ground(l, matte, levels, cancel)?;
    let mut big_g = vec![l_in.clone()];
    for _ in 1..levels {
        let next = down(big_g.last().unwrap());
        big_g.push(next);
    }
    let (lo, hi) = l_in
        .data
        .par_iter()
        .fold(
            || (f32::INFINITY, f32::NEG_INFINITY),
            |(a, b), &v| (a.min(v), b.max(v)),
        )
        .reduce(
            || (f32::INFINITY, f32::NEG_INFINITY),
            |(a, b), (c, d)| (a.min(c), b.max(d)),
        );
    let count = ((hi + STEP - lo) / STEP).ceil().max(1.0) as usize;
    report.levels = levels as u32;
    report.samples = count as u32;
    let mut out: Vec<Plane> = big_g
        .iter()
        .map(|p| Plane::new(p.w, p.h, vec![0.0; p.w * p.h]))
        .collect();
    for j in 0..count {
        cancelled(cancel)?;
        let gj = lo + j as f32 * STEP;
        let remapped = Plane::new(
            l_in.w,
            l_in.h,
            l_in.data.par_iter().map(|&v| remap(v, gj, beta)).collect(),
        );
        let mut g = remapped;
        for i in 0..levels - 1 {
            let coarser = down(&g);
            let upv = up(&coarser, g.w, g.h);
            out[i]
                .data
                .par_iter_mut()
                .zip(&big_g[i].data)
                .zip(&g.data)
                .zip(&upv.data)
                .for_each(|(((o, gg), v), u)| {
                    let wgt = (1.0 - (gg - gj).abs() / STEP).clamp(0.0, 1.0);
                    if wgt > 0.0 {
                        *o += wgt * (v - u);
                    }
                });
            g = coarser;
        }
    }
    let last = levels - 1;
    out[last].data = big_g[last]
        .data
        .iter()
        .map(|&v| remap(v, pivot, beta))
        .collect();
    drop(big_g);
    let mut img = out.pop().unwrap();
    while let Some(level) = out.pop() {
        let mut upv = up(&img, level.w, level.h);
        upv.data
            .par_iter_mut()
            .zip(&level.data)
            .for_each(|(u, v)| *u += v);
        img = upv;
    }
    Ok(img)
}

#[cfg(test)]
#[path = "relief-tests.rs"]
mod tests;

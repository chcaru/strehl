//! Colour outside the output gamut (specular-subject plan GT3).
//!
//! Before this the SDR outputs blended an out-of-gamut colour toward the grey
//! of equal luminance just far enough to land inside (`gamut_map`), which
//! pins the weakest channel at exactly 0 for every such sample, so a
//! saturated surface (the green scarab's elytra) lost its gradation in that
//! channel. The knee compresses instead. Per pixel, the channels' distances
//! below the largest channel, `d = (max - c) / max` (over 1 is outside the
//! gamut), are left alone while the largest of them is at most
//! [`KNEE_THRESHOLD`]; above it that largest distance is compressed so the
//! picture's own 99.9th-percentile distance lands on the gamut's edge (the
//! ACES reference gamut compression's curve, power 1.2), and every channel's
//! distance is scaled by the same ratio. The largest channel stays and the
//! colour moves on the straight line toward the neutral of the same
//! largest channel, so its hue is kept (scaling each channel's distance by
//! its own curve, as the ACES reference does, moved hues 5 to 17 degrees in
//! OKLab on the scarab's colours; ARGUED from a probe, the measured result is
//! in the GT3 record). The grey blend still runs afterwards for what remains
//! (the 0.1 % beyond the limit, and channels over 1).
//!
//! The limit is a property of the photograph in the output's primaries,
//! measured on placed samples (placement scales all three channels alike, so
//! it leaves `d` unchanged) and cached per image.
use crate::{LinearImage, OutputColorSpace, recipe::luma};
use rayon::prelude::*;
use std::sync::Mutex;

/// Distances up to this are left alone.
pub const KNEE_THRESHOLD: f32 = 0.8;
const KNEE_POWER: f32 = 1.2;
/// The limit is never taken over this: past it the knee would desaturate
/// in-gamut colour heavily for a few noisy samples.
const LIMIT_MAX: f32 = 4.0;
const LIMIT_PCT: f64 = 99.9;
/// Samples darker than this placed luminance do not set the limit: near
/// black, noise alone makes any distance.
const VISIBLE: f32 = 1.0 / 512.0;
/// The limit reads about this many samples, on a fixed lattice.
const SAMPLES: usize = 1 << 20;

/// The knee for one photograph and output space.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct GamutKnee {
    /// The picture's distance that lands on the gamut edge; at most 1 is the
    /// identity.
    pub limit: f32,
    /// The curve's scale; 0 for the identity.
    scale: f32,
}

impl GamutKnee {
    pub const IDENTITY: Self = Self {
        limit: 1.0,
        scale: 0.0,
    };

    pub fn new(limit: f32) -> Self {
        if !limit.is_finite() || limit <= 1.0 {
            return Self::IDENTITY;
        }
        let limit = limit.min(LIMIT_MAX);
        let (t, p) = (KNEE_THRESHOLD, KNEE_POWER);
        let scale = (limit - t) / (((1.0 - t) / (limit - t)).powf(-p) - 1.0).powf(1.0 / p);
        Self { limit, scale }
    }

    pub fn is_identity(&self) -> bool {
        self.scale == 0.0
    }

    #[inline]
    fn compress(&self, d: f32) -> f32 {
        let (t, p) = (KNEE_THRESHOLD, KNEE_POWER);
        let x = (d - t) / self.scale;
        t + (d - t) / (1.0 + x.powf(p)).powf(1.0 / p)
    }

    /// Whether the knee moves this linear triple.
    #[inline]
    pub fn touches(&self, v: [f32; 3]) -> bool {
        let m = v[0].max(v[1]).max(v[2]);
        let lo = v[0].min(v[1]).min(v[2]);
        !self.is_identity() && m > 0.0 && (m - lo) / m > KNEE_THRESHOLD
    }

    /// The knee on a linear triple in the output's primaries.
    #[inline]
    pub fn apply(&self, v: [f32; 3]) -> [f32; 3] {
        if self.is_identity() {
            return v;
        }
        let m = v[0].max(v[1]).max(v[2]);
        if m <= 0.0 {
            return v;
        }
        let d = (m - v[0].min(v[1]).min(v[2])) / m;
        if d <= KNEE_THRESHOLD {
            return v;
        }
        let ratio = self.compress(d) / d;
        v.map(|c| m - (m - c) * ratio)
    }

    /// The knee for `image` in `space`, from its own distances (cached).
    pub fn for_picture(image: &LinearImage, space: OutputColorSpace) -> Self {
        Self::new(picture_limit(image, space))
    }
}

/// Blend toward the grey of equal luminance in `space` just far enough that
/// every channel is in 0..1 (the identity inside). For sRGB this is the
/// writer's map, bit for bit.
///
/// A colour with a negative channel takes as its grey the luminance floored
/// at blue's weight times its largest channel (finish.md D1): its own
/// luminance can be zero or below, and the blend toward a grey of 0 needed
/// to lift the negative channel was the whole of it, black. With the floor
/// the largest channel ends at or above the grey, a dark saturated colour.
/// A colour without a negative channel has a luminance at least the floor,
/// and is left on the exact expression it always had.
#[inline]
pub(crate) fn gamut_map(v: [f32; 3], space: OutputColorSpace) -> [f32; 3] {
    if v.iter().all(|x| (0.0..=1.0).contains(x)) {
        return v;
    }
    let y = match space {
        OutputColorSpace::Srgb => luma(v),
        other => other.luminance(v),
    };
    let y = if v.iter().any(|c| *c < 0.0) {
        y.max(space.blue_weight() * v[0].max(v[1]).max(v[2]))
    } else {
        y
    }
    .clamp(0.0, 1.0);
    let mut t = 0.0f32;
    for c in v {
        if c < 0.0 && y - c > 1e-6 {
            t = t.max(-c / (y - c));
        } else if c > 1.0 && c - y > 1e-6 {
            t = t.max((c - 1.0) / (c - y));
        }
    }
    v.map(|c| (c + (y - c) * t.clamp(0.0, 1.0)).clamp(0.0, 1.0))
}

fn percentile(v: &mut [f32], pct: f64) -> f32 {
    let k = (((pct / 100.0) * (v.len() - 1) as f64).round() as usize).min(v.len() - 1);
    *v.select_nth_unstable_by(k, f32::total_cmp).1
}

/// The photograph's 99.9th-percentile distance in `space`, over visible
/// placed samples on a fixed lattice; 1 when there are too few.
fn measure_limit(image: &LinearImage, space: OutputColorSpace) -> f32 {
    let w = image.width as usize;
    lattice_limit(w, image.height as usize, image.baseline, space, |y, x| {
        let i = (y * w + x) * 3;
        [image.pixels[i], image.pixels[i + 1], image.pixels[i + 2]]
    })
    .0
}

/// The lattice the limit reads, for a `width x height` photograph: every
/// `step`-th row and column from 0.
pub fn gamut_lattice_step(width: usize, height: usize) -> usize {
    ((width as f64 * height as f64 / SAMPLES as f64)
        .sqrt()
        .ceil() as usize)
        .max(1)
}

/// [`GamutKnee::for_picture`]'s limit for a photograph given as its linear
/// samples `at(y, x)` (BT.709, unplaced) and `baseline`: the engine's
/// photograph measures the knee this way, so a neutral Develop edit of its
/// master draws exactly the same knee. Also returns the samples read and how
/// many of them are past [`KNEE_THRESHOLD`]. Only lattice points
/// ([`gamut_lattice_step`]) are read.
pub fn lattice_limit(
    width: usize,
    height: usize,
    baseline: Option<crate::DisplayBaseline>,
    space: OutputColorSpace,
    at: impl Fn(usize, usize) -> [f32; 3] + Sync,
) -> (f32, usize, usize) {
    let step = gamut_lattice_step(width, height);
    let at = &at;
    let mut d: Vec<f32> = (0..height.div_ceil(step))
        .into_par_iter()
        .flat_map_iter(|row| {
            let y = row * step;
            (0..width.div_ceil(step)).filter_map(move |col| {
                let raw = at(y, col * step);
                let placed = baseline.map_or(raw, |b| b.place(raw));
                // NaN luminance counts as not visible.
                if luma(placed).partial_cmp(&VISIBLE).is_none_or(|o| o.is_lt()) {
                    return None;
                }
                let p = space.convert_from_linear_srgb(placed);
                let m = p[0].max(p[1]).max(p[2]);
                let lo = p[0].min(p[1]).min(p[2]);
                (m > 0.0 && lo.is_finite()).then(|| (m - lo) / m)
            })
        })
        .collect();
    let n = d.len();
    let past = d.iter().filter(|x| **x > KNEE_THRESHOLD).count();
    if n < 100 {
        return (1.0, n, past);
    }
    (percentile(&mut d, LIMIT_PCT), n, past)
}

/// Cache key: the samples' address, extent, space and placement, and 64
/// samples' bits, so a different photograph at a reused address misses.
fn key(image: &LinearImage, space: OutputColorSpace) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    let mut mix = |x: u64| {
        h ^= x;
        h = h.wrapping_mul(0x0100_0000_01b3);
    };
    mix(image.pixels.as_ptr() as u64);
    mix(image.pixels.len() as u64);
    mix(u64::from(image.width) << 32 | u64::from(image.height));
    mix(space as u64);
    if let Some(b) = image.baseline {
        for v in [b.black, b.white, b.contrast, b.exposure_gain] {
            mix(u64::from(v.to_bits()));
        }
    }
    let n = image.pixels.len();
    for k in 0..64 {
        if n > 0 {
            mix(u64::from(
                image.pixels[(k * 7919 * 3 + k % 3) % n].to_bits(),
            ));
        }
    }
    h
}

/// The gamut cache's identity, as Relief keyed its field until round 3; kept
/// for the test that shows it cannot see a change below the top rows (the
/// gamut cache still uses `key`, with the same blind spot).
#[cfg(test)]
pub(crate) fn image_key(image: &LinearImage) -> u64 {
    key(image, OutputColorSpace::Srgb)
}

/// Limits remembered (16 bytes each): far more than a session keeps open, so
/// a preview never loses the limit it inherited.
const CACHED: usize = 64;
static LIMITS: Mutex<Vec<(u64, f32)>> = Mutex::new(Vec::new());

/// [`measure_limit`], remembered for the last few photographs.
pub(crate) fn picture_limit(image: &LinearImage, space: OutputColorSpace) -> f32 {
    if image.pixels.is_empty() {
        return 1.0;
    }
    if let Some(limit) = crate::gamut_limit::named(space) {
        return limit;
    }
    let k = key(image, space);
    if let Some(&(_, limit)) = LIMITS
        .lock()
        .unwrap_or_else(|e| e.into_inner())
        .iter()
        .find(|(key, _)| *key == k)
    {
        return limit;
    }
    let limit = measure_limit(image, space);
    crate::gamut_limit::say(space, limit);
    let mut cache = LIMITS.lock().unwrap_or_else(|e| e.into_inner());
    if cache.len() >= CACHED {
        cache.remove(0);
    }
    cache.push((k, limit));
    limit
}

/// Remember `from`'s limit in `space` for `to` (a preview of it), so both
/// draw with the same knee.
pub(crate) fn inherit_limit(from: &LinearImage, to: &LinearImage, space: OutputColorSpace) {
    if to.pixels.is_empty() {
        return;
    }
    let limit = picture_limit(from, space);
    let k = key(to, space);
    let mut cache = LIMITS.lock().unwrap_or_else(|e| e.into_inner());
    cache.retain(|(key, _)| *key != k);
    if cache.len() >= CACHED {
        cache.remove(0);
    }
    cache.push((k, limit));
}

/// What the gamut stage does to a photograph's SDR output ([`gamut_census`]).
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct GamutCensus {
    /// Pixels read.
    pub pixels: u64,
    /// The knee's limit (at most 1: the identity).
    pub limit: f32,
    /// Share of pixels with a channel under 0 or over 1 before the stage.
    pub outside: f64,
    /// Share of pixels the knee moved.
    pub knee: f64,
    /// Share of channel samples at 0 or 1 after the grey blend alone (the
    /// earlier output) and after the knee and the blend.
    pub clipped_map: f64,
    pub clipped_knee: f64,
    /// Over the brightest 1 % (luminance before the stage): the mean absolute
    /// OKLab hue change, degrees, of the earlier output and of the knee's.
    pub hue_map_deg: f64,
    pub hue_knee_deg: f64,
}

/// OKLab hue angle of a linear BT.709 triple, degrees (negative channels
/// allowed); `None` for a neutral.
pub fn hue_deg(v: [f32; 3]) -> Option<f64> {
    let [r, g, b] = v.map(f64::from);
    let l = (0.412_221_470_8 * r + 0.536_332_536_3 * g + 0.051_445_992_9 * b).cbrt();
    let m = (0.211_903_498_2 * r + 0.680_699_545_1 * g + 0.107_396_956_6 * b).cbrt();
    let s = (0.088_302_461_9 * r + 0.281_718_837_6 * g + 0.629_978_700_5 * b).cbrt();
    let a = 1.977_998_495_1 * l - 2.428_592_205 * m + 0.450_593_709_9 * s;
    let bb = 0.025_904_037_1 * l + 0.782_771_766_2 * m - 0.808_675_766 * s;
    (a.hypot(bb) > 1e-6).then(|| bb.atan2(a).to_degrees())
}

fn hue_gap(a: [f32; 3], b: [f32; 3]) -> Option<f64> {
    let d = (hue_deg(a)? - hue_deg(b)?).rem_euclid(360.0);
    Some(d.min(360.0 - d))
}

/// The SDR values in `space`'s primaries before the gamut stage, linear,
/// over `rect` (`[x0, y0, x1, y1)`) on every `step`-th row and column.
fn pre_gamut(
    image: &LinearImage,
    recipe: &crate::DevelopmentRecipe,
    space: OutputColorSpace,
    rect: [u32; 4],
    step: u32,
) -> anyhow::Result<(Vec<[f32; 3]>, usize)> {
    recipe.validate()?;
    image.validate_extent()?;
    let [x0, y0, x1, y1] = rect;
    anyhow::ensure!(
        x0 < x1 && y0 < y1 && x1 <= image.width && y1 <= image.height && step > 0,
        "the census rectangle must lie inside the photograph"
    );
    let stage = recipe
        .has_neighbourhood()
        .then(|| crate::Neighbourhood::new(image, recipe));
    let prepared = recipe.without_neighbourhood();
    let prepared = prepared.prepare();
    let columns: Vec<u32> = (x0..x1).step_by(step as usize).collect();
    let values = (y0..y1)
        .step_by(step as usize)
        .collect::<Vec<_>>()
        .into_par_iter()
        .flat_map_iter(|y| {
            let staged = stage.as_ref().map(|s| s.region([x0, y, x1, y + 1]));
            let prepared = &prepared;
            columns.iter().map(move |&x| {
                let (mut raw, uv) = image.raw_uv((y * image.width + x) as usize);
                if let Some(s) = &staged {
                    let j = (x - x0) as usize * 3;
                    raw = [s[j], s[j + 1], s[j + 2]];
                }
                space.convert_from_linear_srgb(image.display_linear(raw, uv, prepared))
            })
        })
        .collect();
    Ok((values, columns.len()))
}

/// The gamut stage on `image` developed by `recipe` (the neighbourhood
/// stage included), over `rect` (`[x0, y0, x1, y1)`, whole by default) on
/// every `step`-th row and column, in `space`'s primaries.
pub fn gamut_census(
    image: &LinearImage,
    recipe: &crate::DevelopmentRecipe,
    space: OutputColorSpace,
    rect: Option<[u32; 4]>,
    step: u32,
) -> anyhow::Result<GamutCensus> {
    let rect = rect.unwrap_or([0, 0, image.width, image.height]);
    let (values, _) = pre_gamut(image, recipe, space, rect, step)?;
    let knee = GamutKnee::for_picture(image, space);
    let n = values.len() as f64;
    let at_edge = |p: [f32; 3]| p.iter().filter(|c| **c <= 0.0 || **c >= 1.0).count();
    let counts = values
        .par_iter()
        .map(|&v| {
            [
                usize::from(v.iter().any(|c| *c < 0.0 || *c > 1.0)),
                usize::from(knee.touches(v)),
                at_edge(gamut_map(v, space)),
                at_edge(gamut_map(knee.apply(v), space)),
            ]
        })
        .reduce(|| [0; 4], |a, b| std::array::from_fn(|k| a[k] + b[k]));
    let mut lum: Vec<f32> = values.par_iter().map(|v| space.luminance(*v)).collect();
    let cut = percentile(&mut lum, 99.0);
    let srgb = |p: [f32; 3]| space.to_linear_srgb(p);
    let gaps: Vec<[Option<f64>; 2]> = values
        .par_iter()
        .filter(|v| space.luminance(**v) >= cut)
        .map(|&v| {
            [
                hue_gap(srgb(v), srgb(gamut_map(v, space))),
                hue_gap(srgb(v), srgb(gamut_map(knee.apply(v), space))),
            ]
        })
        .collect();
    let mean = |k: usize| {
        let got: Vec<f64> = gaps.iter().filter_map(|g| g[k]).collect();
        if got.is_empty() {
            0.0
        } else {
            got.iter().sum::<f64>() / got.len() as f64
        }
    };
    Ok(GamutCensus {
        pixels: values.len() as u64,
        limit: knee.limit,
        outside: counts[0] as f64 / n,
        knee: counts[1] as f64 / n,
        clipped_map: counts[2] as f64 / (3.0 * n),
        clipped_knee: counts[3] as f64 / (3.0 * n),
        hue_map_deg: mean(0),
        hue_knee_deg: mean(1),
    })
}

/// For review: `rect` of the SDR view in `space` as 8-bit codes, the
/// earlier grey blend alone and with the knee (width, then the two).
pub fn gamut_crops(
    image: &LinearImage,
    recipe: &crate::DevelopmentRecipe,
    space: OutputColorSpace,
    rect: [u32; 4],
) -> anyhow::Result<(usize, Vec<u8>, Vec<u8>)> {
    let (values, width) = pre_gamut(image, recipe, space, rect, 1)?;
    let knee = GamutKnee::for_picture(image, space);
    let code = |k: &GamutKnee| -> Vec<u8> {
        values
            .par_iter()
            .flat_map_iter(|&v| {
                image
                    .display_finish(v, k, space)
                    .map(|c| (c * 255.0 + 0.5) as u8)
            })
            .collect()
    };
    Ok((width, code(&GamutKnee::IDENTITY), code(&knee)))
}

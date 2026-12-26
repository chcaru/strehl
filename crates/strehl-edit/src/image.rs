use std::fs::File;
use std::io::{BufReader, BufWriter, Write};
use std::path::Path;

use anyhow::{Context, Result, bail, ensure};
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use tiff::{
    ColorType,
    decoder::{Decoder, DecodingResult},
    encoder::{TiffEncoder, colortype},
    tags::Tag,
};

use crate::DevelopmentRecipe;
use crate::gamut::{GamutKnee, gamut_map};
use crate::recipe::PixelRecipe;

pub(crate) struct IccBytes<'a>(pub(crate) &'a [u8]);
impl tiff::encoder::TiffValue for IccBytes<'_> {
    const BYTE_LEN: u8 = 1;
    const FIELD_TYPE: tiff::tags::Type = tiff::tags::Type::UNDEFINED;
    fn count(&self) -> usize {
        self.0.len()
    }
    fn data(&self) -> std::borrow::Cow<'_, [u8]> {
        std::borrow::Cow::Borrowed(self.0)
    }
}

pub const LINEAR_MASTER_DESCRIPTION: &str = "Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; unclipped pre-tone values; 1.0 is sensor-normalized reference white.";

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ImageOrigin {
    SceneLinear,
    /// Existing SDR photograph, linearized for editing. Clipped detail cannot be recovered.
    DisplayReferred,
}

/// Recorded legacy viewing placement, separate from the unclipped master samples.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DisplayBaseline {
    pub black: f32,
    pub white: f32,
    pub contrast: f32,
    pub exposure_gain: f32,
    /// The knee of the highlight shoulder ([`highlight_shoulder`]) on the
    /// SDR view, in placed units; `None` (and absent from the master's
    /// description) for no shoulder. Set when the white point was placed on
    /// the subject's diffuse level (plan S4/X6), so glints above it roll off
    /// instead of clipping.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shoulder: Option<f32>,
}

/// The highlight shoulder of a placed linear triple: below the knee `k` the
/// identity; above it the brightest channel `m` goes to
/// `k + (1 - k)(1 - exp(-(m - k) / (1 - k)))` (slope one at the knee, never
/// reaching one) and the other channels are scaled with it, so the colour's
/// chromaticity is kept and no channel exceeds one. The engine's photograph
/// and the desktop's SDR view call this one function.
#[inline]
pub fn highlight_shoulder(v: [f32; 3], knee: f32) -> [f32; 3] {
    let m = v[0].max(v[1]).max(v[2]);
    if m <= knee {
        return v;
    }
    let room = 1.0 - knee;
    let rolled = knee + room * (1.0 - (-(m - knee) / room).exp());
    let scale = rolled / m;
    v.map(|x| x * scale)
}

impl DisplayBaseline {
    pub(crate) fn validate(&self) -> Result<()> {
        ensure!(
            [self.black, self.white, self.contrast, self.exposure_gain]
                .iter()
                .all(|v| v.is_finite())
                && self.white > self.black
                && (0.0..=1.0).contains(&self.contrast)
                && self.exposure_gain > 0.0
                && self
                    .shoulder
                    .is_none_or(|k| k.is_finite() && (0.5..1.0).contains(&k)),
            "invalid display baseline"
        );
        Ok(())
    }
    /// The tone placement: one gain from the colour's norm, applied to all
    /// three channels. The norm is the luminance, floored at the smallest
    /// luminance weight times the largest channel (finish.md D1): equal to
    /// the luminance, bit for bit, for every colour without a negative
    /// channel, and positive for a saturated blue or violet outside BT.709
    /// whose luminance is not, which this rule used to render black. Black
    /// is still returned when no channel is positive (the ground's noise).
    pub(crate) fn place(&self, v: [f32; 3]) -> [f32; 3] {
        let n = crate::recipe::luma(v).max(0.0722 * v[0].max(v[1]).max(v[2]));
        if n <= 0.0 {
            return [0.0; 3];
        }
        let s = 1.0 / (self.white - self.black);
        let y = (n - self.black) * s;
        let soft = 0.5 * (y + (y * y + 0.004 * 0.004).sqrt());
        let gain = (soft / n).min(s) * self.exposure_gain;
        v.map(|x| x * gain)
    }
}

#[derive(Debug, Clone)]
pub struct LinearImage {
    pub width: u32,
    pub height: u32,
    /// Interleaved RGB in linear BT.709/D65. Negative and >1 values are preserved.
    pub pixels: Vec<f32>,
    pub origin: ImageOrigin,
    pub baseline: Option<DisplayBaseline>,
    /// Only the enabled source-range repairs were applied during stacking.
    /// Tone controls in this provenance are not baked into the master.
    pub baked_recipe: Option<DevelopmentRecipe>,
}

impl LinearImage {
    pub fn validate(&self) -> Result<()> {
        let count = image_samples(self.width, self.height)?;
        ensure!(
            self.pixels.len() == count,
            "RGB sample count does not match image dimensions"
        );
        ensure!(
            self.pixels.iter().all(|v| v.is_finite()),
            "image contains non-finite samples"
        );
        if let Some(baseline) = self.baseline {
            baseline.validate()?;
        }
        if let Some(recipe) = &self.baked_recipe {
            recipe.validate()?;
        }
        Ok(())
    }

    /// Dimensions and sample count only; no scan of the samples.
    pub(crate) fn validate_extent(&self) -> Result<()> {
        ensure!(
            self.pixels.len() == image_samples(self.width, self.height)?,
            "RGB sample count does not match image dimensions"
        );
        Ok(())
    }

    /// Area-averaged linear preview. Never resizes an already-developed SDR view.
    pub fn preview(&self, max_edge: u32) -> Self {
        let max_edge = max_edge.max(1);
        let scale = self.width.max(self.height) as f32 / max_edge as f32;
        if scale <= 1.0 {
            let preview = self.clone();
            crate::relief::register_preview(self, &preview, max_edge);
            return preview;
        }
        let width = ((self.width as f32 / scale).round() as u32).max(1);
        let height = ((self.height as f32 / scale).round() as u32).max(1);
        let mut pixels = vec![0.0; width as usize * height as usize * 3];
        pixels
            .par_chunks_mut(width as usize * 3)
            .enumerate()
            .for_each(|(y, row)| {
                let y0 = y * self.height as usize / height as usize;
                let y1 = ((y + 1) * self.height as usize / height as usize).max(y0 + 1);
                for (x, out) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                    let x0 = x * self.width as usize / width as usize;
                    let x1 = ((x + 1) * self.width as usize / width as usize).max(x0 + 1);
                    let mut sum = [0.0f64; 3];
                    for sy in y0..y1 {
                        for sx in x0..x1 {
                            let i = (sy * self.width as usize + sx) * 3;
                            for (c, value) in sum.iter_mut().enumerate() {
                                *value += f64::from(self.pixels[i + c]);
                            }
                        }
                    }
                    let n = ((x1 - x0) * (y1 - y0)) as f64;
                    for c in 0..3 {
                        out[c] = (sum[c] / n) as f32;
                    }
                }
            });
        let preview = Self {
            width,
            height,
            pixels,
            origin: self.origin,
            baseline: self.baseline,
            baked_recipe: self.baked_recipe.clone(),
        };
        // The view's gamut knee is the photograph's (GT3): a preview drawn
        // beside full-size tiles must not take its own limit.
        crate::gamut::inherit_limit(self, &preview, crate::OutputColorSpace::Srgb);
        // Relief's caches know the preview by its photograph's identity.
        crate::relief::register_preview(self, &preview, max_edge);
        preview
    }

    fn layers_after(&self, recipe: &DevelopmentRecipe) -> crate::layers::Layers {
        let size = [self.width, self.height];
        crate::layers::Layers::new(recipe, crate::LayerPlace::After, size)
    }

    pub fn render_sdr8(&self, recipe: &DevelopmentRecipe) -> Result<Vec<u8>> {
        self.render_sdr(recipe, |v| (v * 255.0 + 0.5) as u8)
    }

    pub fn render_sdr16(&self, recipe: &DevelopmentRecipe) -> Result<Vec<u16>> {
        self.render_sdr(recipe, |v| (v * 65535.0 + 0.5) as u16)
    }

    /// The whole SDR view, quantized by `code`. The knee is this
    /// photograph's, also when the neighbourhood stage runs first.
    fn render_sdr<T: Copy + Default + Send>(
        &self,
        recipe: &DevelopmentRecipe,
        code: impl Fn(f32) -> T + Sync,
    ) -> Result<Vec<T>> {
        self.validate()?;
        recipe.validate()?;
        let knee = self.srgb_knee();
        let staged = self.staged_for_finish(recipe, &std::sync::atomic::AtomicBool::new(false))?;
        let (image, recipe) = match &staged {
            Some(staged) => (staged, recipe.without_neighbourhood()),
            None => (self, recipe.clone()),
        };
        let prepared = recipe.prepare();
        let over = self.layers_after(&recipe);
        let mut result = vec![T::default(); image.pixels.len()];
        result.par_chunks_mut(3).enumerate().for_each(|(i, out)| {
            let rgb = image.display_at(i, &prepared, &knee);
            let rgb = over.over_display(rgb, image.raw_uv(i).1, crate::OutputColorSpace::Srgb);
            for c in 0..3 {
                out[c] = code(rgb[c]);
            }
        });
        Ok(result)
    }

    /// Develop an ROI without rebasing normalized annotation coordinates.
    pub fn render_region_sdr8(
        &self,
        recipe: &DevelopmentRecipe,
        min: [f32; 2],
        max: [f32; 2],
        max_edge: u32,
    ) -> Result<(u32, u32, Vec<u8>)> {
        recipe.validate()?;
        ensure!(
            self.pixels.len() == image_samples(self.width, self.height)?,
            "invalid image sample count"
        );
        ensure!(
            min.iter()
                .chain(max.iter())
                .all(|v| v.is_finite() && (0.0..=1.0).contains(v))
                && max[0] > min[0]
                && max[1] > min[1],
            "preview region must be a normalized positive rectangle"
        );
        let x0 = (min[0] * self.width as f32).floor() as u32;
        let y0 = (min[1] * self.height as f32).floor() as u32;
        let x1 = (max[0] * self.width as f32).ceil().min(self.width as f32) as u32;
        let y1 = (max[1] * self.height as f32).ceil().min(self.height as f32) as u32;
        let rw = (x1 - x0).max(1);
        let rh = (y1 - y0).max(1);
        let scale = rw.max(rh) as f32 / max_edge.max(1) as f32;
        let width = (rw as f32 / scale.max(1.0)).round().max(1.0) as u32;
        let height = (rh as f32 / scale.max(1.0)).round().max(1.0) as u32;
        let prepared = recipe.prepare();
        let over = self.layers_after(recipe);
        let knee = self.srgb_knee();
        let dither = crate::finish_switches::dither_on();
        let mut rgb = vec![0u8; (width * height * 3) as usize];
        // Relief (lane relief): only when it is on; the paths below are the
        // old code.
        if let Some(relief) = crate::relief::relief(
            self,
            recipe,
            None,
            &std::sync::atomic::AtomicBool::new(false),
        )? {
            let stage = recipe
                .has_neighbourhood()
                .then(|| crate::Neighbourhood::new(self, recipe));
            rgb.par_chunks_mut(width as usize * 3)
                .enumerate()
                .for_each_init(Vec::new, |buffer, (row, line)| {
                    let y = y0 + (row as u32 * rh / height);
                    let gains = relief.row(x0, y, rw as usize, buffer);
                    let staged = stage
                        .as_ref()
                        .map(|s| s.region([x0, y, x1.max(x0 + 1), y + 1]));
                    for (col, p) in line.chunks_mut(3).enumerate() {
                        let x = x0 + (col as u32 * rw / width);
                        let (raw, uv) = self.raw_uv((y * self.width + x) as usize);
                        let raw = match &staged {
                            Some(values) => {
                                let i = ((x - x0) * 3) as usize;
                                [values[i], values[i + 1], values[i + 2]]
                            }
                            None => raw,
                        };
                        let today = self.display_sample(raw, uv, &prepared, &knee);
                        let g = relief.gain(
                            gains[(x - x0) as usize],
                            crate::relief::displayed_light(today),
                        );
                        let c = if g == 1.0 {
                            today
                        } else {
                            self.display_sample(raw.map(|v| v * g), uv, &prepared, &knee)
                        };
                        let c = over.over_display(c, uv, crate::OutputColorSpace::Srgb);
                        for ch in 0..3 {
                            p[ch] = crate::dither::code8(c[ch], x, y, dither);
                        }
                    }
                });
            return Ok((width, height, rgb));
        }
        if recipe.has_neighbourhood() {
            // Stage only the sampled rows, each with its halo.
            let stage = crate::Neighbourhood::new(self, recipe);
            rgb.par_chunks_mut(width as usize * 3)
                .enumerate()
                .for_each(|(row, line)| {
                    let y = y0 + (row as u32 * rh / height);
                    let staged = stage.region([x0, y, x1.max(x0 + 1), y + 1]);
                    for (col, p) in line.chunks_mut(3).enumerate() {
                        let x = x0 + (col as u32 * rw / width);
                        let i = ((x - x0) * 3) as usize;
                        let raw = [staged[i], staged[i + 1], staged[i + 2]];
                        let (_, uv) = self.raw_uv((y * self.width + x) as usize);
                        let c = self.display_sample(raw, uv, &prepared, &knee);
                        let c = over.over_display(c, uv, crate::OutputColorSpace::Srgb);
                        for ch in 0..3 {
                            p[ch] = crate::dither::code8(c[ch], x, y, dither);
                        }
                    }
                });
            return Ok((width, height, rgb));
        }
        rgb.par_chunks_mut(3).enumerate().for_each(|(i, p)| {
            let x = x0 + ((i % width as usize) as u32 * rw / width);
            let y = y0 + ((i / width as usize) as u32 * rh / height);
            let i = (y * self.width + x) as usize;
            let c = self.display_at(i, &prepared, &knee);
            let c = over.over_display(c, self.raw_uv(i).1, crate::OutputColorSpace::Srgb);
            for ch in 0..3 {
                p[ch] = crate::dither::code8(c[ch], x, y, dither);
            }
        });
        Ok((width, height, rgb))
    }

    pub fn validate_source_repairs(&self, recipe: &DevelopmentRecipe) -> Result<()> {
        let active = |r: &DevelopmentRecipe| {
            r.regions
                .iter()
                .filter(|x| x.enabled && x.source_range.is_some())
                .map(|x| {
                    (
                        x.id.clone(),
                        x.shape.clone(),
                        x.feather,
                        x.source_range.clone(),
                    )
                })
                .collect::<Vec<_>>()
        };
        let wanted = active(recipe);
        let baked = self.baked_recipe.as_ref().map(active).unwrap_or_default();
        ensure!(
            wanted == baked,
            "source-range repair settings differ from this master; restack before export"
        );
        Ok(())
    }

    /// Developed linear BT.709, including the stored baseline and recipe.
    /// Values above reference white remain above 1, as in native HDR display.
    /// `i` must address a pixel in this image, just as for `display_pixel`.
    pub fn developed_pixel(&self, i: usize, recipe: &DevelopmentRecipe) -> [f32; 3] {
        self.developed_at(i, recipe)
    }

    /// `developed_pixel` for loops: prepare the recipe once, outside the loop.
    pub fn developed_pixel_prepared(
        &self,
        i: usize,
        recipe: &crate::PreparedRecipe<'_>,
    ) -> [f32; 3] {
        self.developed_at(i, recipe)
    }

    /// `display_pixel` for loops: prepare the recipe and take the knee
    /// ([`Self::srgb_knee`]) once, outside the loop.
    pub fn display_pixel_prepared(
        &self,
        i: usize,
        recipe: &crate::PreparedRecipe<'_>,
        knee: &GamutKnee,
    ) -> [f32; 3] {
        self.display_at(i, recipe, knee)
    }

    /// Source pixel `i` and its pixel-centre normalized coordinate.
    #[inline]
    pub(crate) fn raw_uv(&self, i: usize) -> ([f32; 3], [f32; 2]) {
        let p = &self.pixels[i * 3..i * 3 + 3];
        let uv = [
            ((i % self.width as usize) as f32 + 0.5) / self.width as f32,
            ((i / self.width as usize) as f32 + 0.5) / self.height as f32,
        ];
        ([p[0], p[1], p[2]], uv)
    }

    #[inline]
    pub(crate) fn developed_at<R: PixelRecipe + ?Sized>(&self, i: usize, recipe: &R) -> [f32; 3] {
        let (raw, uv) = self.raw_uv(i);
        self.developed_sample(raw, uv, recipe)
    }

    #[inline]
    pub(crate) fn display_at<R: PixelRecipe + ?Sized>(
        &self,
        i: usize,
        recipe: &R,
        knee: &GamutKnee,
    ) -> [f32; 3] {
        let (raw, uv) = self.raw_uv(i);
        self.display_sample(raw, uv, recipe, knee)
    }

    /// The sRGB knee for this photograph's SDR view (plan GT3; cached).
    pub fn srgb_knee(&self) -> GamutKnee {
        GamutKnee::for_picture(self, crate::OutputColorSpace::Srgb)
    }

    pub(crate) fn developed_sample<R: PixelRecipe + ?Sized>(
        &self,
        raw: [f32; 3],
        uv: [f32; 2],
        recipe: &R,
    ) -> [f32; 3] {
        let base = self.baseline.map_or(raw, |b| b.place(raw));
        let developed = recipe.pixel(base, uv);
        // Match the original SDR midtone style while retaining HDR headroom.
        // The display S-curve is extended with its positive tangent above white;
        // evaluating the cubic there would fold the highlight order backwards.
        self.baseline.map_or(developed, |b| {
            developed.map(|linear| {
                if linear < 0.0 {
                    return linear;
                }
                let x = if linear <= 0.0031308 {
                    linear * 12.92
                } else {
                    1.055 * linear.powf(1.0 / 2.4) - 0.055
                };
                let styled = if x <= 1.0 {
                    x + (x * x * (3.0 - 2.0 * x) - x) * b.contrast
                } else {
                    1.0 + (x - 1.0) * (1.0 - b.contrast).max(0.01)
                };
                srgb_decode(styled)
            })
        })
    }

    pub fn display_pixel(&self, i: usize, recipe: &DevelopmentRecipe) -> [f32; 3] {
        // Baseline stays fixed while editing. Exposure is applied after its placement
        // so an auto-tone cannot silently cancel a commanded exposure adjustment.
        self.display_at(i, recipe, &self.srgb_knee())
    }

    /// The SDR view in linear BT.709 before the gamut decision: the recipe on
    /// the placed sample, then the highlight shoulder as the engine's
    /// photograph has it (the HDR rendering keeps the headroom).
    #[inline]
    pub(crate) fn display_linear<R: PixelRecipe + ?Sized>(
        &self,
        raw: [f32; 3],
        uv: [f32; 2],
        recipe: &R,
    ) -> [f32; 3] {
        let base = self.baseline.map_or(raw, |b| b.place(raw));
        let rgb = recipe.pixel(base, uv);
        match self.baseline.and_then(|b| b.shoulder) {
            Some(knee) => highlight_shoulder(rgb, knee),
            None => rgb,
        }
    }

    /// A [`Self::display_linear`] value in `space`'s primaries, brought into
    /// the gamut (knee, then the grey blend; a placed master only) and coded
    /// with the sRGB transfer and the baseline's display contrast.
    #[inline]
    pub(crate) fn display_finish(
        &self,
        v: [f32; 3],
        knee: &GamutKnee,
        space: crate::OutputColorSpace,
    ) -> [f32; 3] {
        let rgb = if self.baseline.is_some() {
            gamut_map(knee.apply(v), space)
        } else {
            v
        };
        rgb.map(|v| {
            let x = srgb_encode(v);
            self.baseline
                .map_or(x, |b| x + (x * x * (3.0 - 2.0 * x) - x) * b.contrast)
        })
    }

    #[inline]
    pub(crate) fn display_sample<R: PixelRecipe + ?Sized>(
        &self,
        raw: [f32; 3],
        uv: [f32; 2],
        recipe: &R,
        knee: &GamutKnee,
    ) -> [f32; 3] {
        self.display_finish(
            self.display_linear(raw, uv, recipe),
            knee,
            crate::OutputColorSpace::Srgb,
        )
    }
}

pub(crate) fn image_samples(w: u32, h: u32) -> Result<usize> {
    ensure!(w > 0 && h > 0, "image dimensions must be nonzero");
    let pixels = u64::from(w) * u64::from(h);
    ensure!(
        pixels <= 200_000_000,
        "image exceeds the 200-megapixel editing limit"
    );
    Ok(usize::try_from(pixels * 3)?)
}

pub(crate) fn srgb_encode(v: f32) -> f32 {
    let v = v.clamp(0.0, 1.0);
    if v <= 0.0031308 {
        v * 12.92
    } else {
        1.055 * v.powf(1.0 / 2.4) - 0.055
    }
}
pub(crate) fn srgb_decode(v: f32) -> f32 {
    if v <= 0.04045 {
        v / 12.92
    } else {
        ((v + 0.055) / 1.055).powf(2.4)
    }
}

/// Width and height of a picture file, without its pixels.
pub(crate) fn picture_size(path: &Path) -> Result<[u32; 2]> {
    let end = path
        .extension()
        .and_then(|e| e.to_str())
        .unwrap_or_default();
    let (w, h) = match end.to_ascii_lowercase().as_str() {
        "tif" | "tiff" => Decoder::new(BufReader::new(File::open(path)?))?.dimensions()?,
        _ => image::image_dimensions(path)?,
    };
    Ok([w, h])
}

pub fn load_tiff(path: &Path) -> Result<LinearImage> {
    let mut decoder = Decoder::new(BufReader::new(
        File::open(path).with_context(|| format!("opening {}", path.display()))?,
    ))?;
    let (width, height) = decoder.dimensions()?;
    let samples = image_samples(width, height)?;
    let mut limits = tiff::decoder::Limits::default();
    // The 33 MP RGB32 master is ~396 MB, above tiff's default 256 MiB limit.
    // Bound this to the validated dimensions instead of disabling limits.
    // TIFF also charges decoded metadata values to this limit, so a tiny
    // photograph still needs room for its ICC profile and recipe.
    limits.decoding_buffer_size = samples
        .checked_mul(4)
        .context("TIFF size overflow")?
        .max(2 * 1024 * 1024);
    limits.ifd_value_size = 2 * 1024 * 1024;
    decoder = decoder.with_limits(limits);
    let (description, color, input_space) = tiff_metadata(&mut decoder)?;
    let (mut pixels, origin) = match (color, decoder.read_image()?) {
        (ColorType::RGB(32), DecodingResult::F32(v)) => (v, ImageOrigin::SceneLinear),
        (ColorType::RGB(16), DecodingResult::U16(v)) => (
            v.into_par_iter()
                .map(|x| srgb_decode(x as f32 / 65535.0))
                .collect(),
            ImageOrigin::DisplayReferred,
        ),
        (ColorType::RGB(8), DecodingResult::U8(v)) => (
            v.into_par_iter()
                .map(|x| srgb_decode(x as f32 / 255.0))
                .collect(),
            ImageOrigin::DisplayReferred,
        ),
        _ => bail!("editing supports Strehl RGB32-float masters and sRGB RGB8/RGB16 TIFFs"),
    };
    if input_space != crate::OutputColorSpace::Srgb && origin == ImageOrigin::DisplayReferred {
        pixels.par_chunks_mut(3).for_each(|p| {
            p.copy_from_slice(&input_space.to_linear_srgb([p[0], p[1], p[2]]));
        });
    }
    tiff_image(width, height, pixels, origin, &description)
}

fn tiff_metadata<R: std::io::Read + std::io::Seek>(
    decoder: &mut Decoder<R>,
) -> Result<(String, ColorType, crate::OutputColorSpace)> {
    let description = decoder
        .get_tag_ascii_string(Tag::ImageDescription)
        .unwrap_or_default();
    let color = decoder.colortype()?;
    let mut input_space = crate::OutputColorSpace::Srgb;
    if matches!(color, ColorType::RGB(8) | ColorType::RGB(16))
        && decoder.find_tag(Tag::IccProfile)?.is_some()
    {
        let profile = decoder.get_tag_u8_vec(Tag::IccProfile)?;
        input_space = [crate::OutputColorSpace::Srgb, crate::OutputColorSpace::DisplayP3, crate::OutputColorSpace::Rec2020]
            .into_iter().find(|&space| profile == crate::icc::icc_output_v2(space, false))
            .context("this TIFF has an unsupported embedded color profile; convert it to sRGB before editing (foreign profiles are never silently relabeled)")?;
    }
    match color {
        ColorType::RGB(32) => {
            ensure!(
                description.starts_with(LINEAR_MASTER_DESCRIPTION),
                "float TIFF must identify a Strehl scene-linear BT.709 master; unknown primaries are not assumed"
            );
        }
        ColorType::RGB(16) | ColorType::RGB(8) => {
            ensure!(
                !description.contains("camera-native") && !description.starts_with("Linear sRGB"),
                "this TIFF is not an sRGB display photograph; use a scene-linear master"
            );
        }
        _ => bail!("editing supports Strehl RGB32-float masters and sRGB RGB8/RGB16 TIFFs"),
    }
    Ok((description, color, input_space))
}

fn tiff_image(
    width: u32,
    height: u32,
    pixels: Vec<f32>,
    origin: ImageOrigin,
    description: &str,
) -> Result<LinearImage> {
    let baseline = description
        .lines()
        .find_map(|line| line.strip_prefix("DisplayBaseline: "))
        .map(serde_json::from_str)
        .transpose()
        .context("reading master display baseline")?;
    let baked_recipe = description
        .lines()
        .find_map(|line| line.strip_prefix("BakedSourceRecipe: "))
        .map(serde_json::from_str)
        .transpose()
        .context("reading master source-repair provenance")?;
    let image = LinearImage {
        width,
        height,
        pixels,
        origin,
        baseline,
        baked_recipe,
    };
    image.validate()?;
    // Relief's caches know a loaded master by a number given to this load
    // (no pixel is read here).
    crate::relief::register_load(&image);
    Ok(image)
}

#[path = "image-thumbnail.rs"]
mod thumbnail;
pub use thumbnail::load_tiff_thumbnail;

pub fn save_linear_tiff(path: &Path, image: &LinearImage) -> Result<()> {
    image.validate()?;
    ensure!(
        image.origin == ImageOrigin::SceneLinear,
        "a display-referred photograph cannot be relabeled as a scene-linear master"
    );
    let mut encoder = TiffEncoder::new(BufWriter::new(File::create(path)?))?;
    let mut output = encoder.new_image::<colortype::RGB32Float>(image.width, image.height)?;
    let mut description = match image.baseline {
        Some(b) => format!(
            "{LINEAR_MASTER_DESCRIPTION}\nDisplayBaseline: {}",
            serde_json::to_string(&b)?
        ),
        None => LINEAR_MASTER_DESCRIPTION.into(),
    };
    if let Some(recipe) = &image.baked_recipe {
        description.push_str("\nBakedSourceRecipe: ");
        description.push_str(&serde_json::to_string(recipe)?);
    }
    output
        .encoder()
        .write_tag(Tag::ImageDescription, description.as_str())?;
    output
        .encoder()
        .write_tag(Tag::Software, "Strehl scene-linear master v1")?;
    output
        .encoder()
        .write_tag(Tag::IccProfile, IccBytes(&crate::icc::icc_srgb_v2(true)))?;
    output.write_data(&image.pixels)?;
    Ok(())
}

pub fn save_sdr_tiff(path: &Path, image: &LinearImage, recipe: &DevelopmentRecipe) -> Result<()> {
    image.validate_source_repairs(recipe)?;
    let pixels = image.render_sdr16(recipe)?;
    let description = format!(
        "sRGB (IEC 61966-2-1), BT.709/D65; Strehl development recipe: {}",
        serde_json::to_string(recipe)?
    );
    crate::publish::new_file(path, |file| {
        let mut buffered = BufWriter::new(file);
        {
            let mut encoder = TiffEncoder::new(&mut buffered)?;
            let mut output = encoder.new_image::<colortype::RGB16>(image.width, image.height)?;
            output
                .encoder()
                .write_tag(Tag::ImageDescription, description.as_str())?;
            output
                .encoder()
                .write_tag(Tag::Software, "Strehl development v1")?;
            output
                .encoder()
                .write_tag(Tag::IccProfile, IccBytes(&crate::icc::icc_srgb_v2(false)))?;
            output.write_data(&pixels)?;
        }
        buffered.flush().context("flushing completed SDR TIFF")
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hdr_baseline_matches_sdr_midtone_but_preserves_monotone_headroom() {
        let image = LinearImage {
            width: 8,
            height: 1,
            pixels: [0.001, 0.02, 0.18, 0.5, 0.99, 1.5, 3.0, 10.0]
                .into_iter()
                .flat_map(|x| [x; 3])
                .collect(),
            origin: ImageOrigin::SceneLinear,
            baseline: Some(DisplayBaseline {
                black: 0.0,
                white: 1.0,
                contrast: 0.55,
                exposure_gain: 1.0,
                shoulder: None,
            }),
            baked_recipe: None,
        };
        let recipe = DevelopmentRecipe::default();
        let hdr: Vec<f32> = (0..8)
            .map(|i| image.developed_pixel(i, &recipe)[0])
            .collect();
        for (i, value) in hdr.iter().enumerate().take(5) {
            let sdr_linear = srgb_decode(image.display_pixel(i, &recipe)[0]);
            assert!((value - sdr_linear).abs() < 1e-6);
        }
        assert!(
            hdr.windows(2).all(|p| p[1] > p[0]),
            "HDR contrast folded highlight order"
        );
        assert!(hdr[7] > 1.0, "HDR was clipped to SDR white");
    }

    /// A baseline with a shoulder (white on the subject, plan S4/X6): the SDR
    /// view rolls a glint off below white exactly as `highlight_shoulder`
    /// does after the placement, tones below the knee are untouched, the HDR
    /// rendering keeps its headroom, and the master's description carries
    /// the knee only when there is one.
    #[test]
    fn a_shoulder_rolls_off_the_sdr_view_only() {
        let base = DisplayBaseline {
            black: 0.0,
            white: 0.5,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: None,
        };
        let with = DisplayBaseline {
            shoulder: Some(0.8),
            ..base
        };
        let image = |b: DisplayBaseline| LinearImage {
            width: 3,
            height: 1,
            pixels: [0.2f32, 0.6, 4.0]
                .into_iter()
                .flat_map(|x| [x, 0.8 * x, 0.5 * x])
                .collect(),
            origin: ImageOrigin::SceneLinear,
            baseline: Some(b),
            baked_recipe: None,
        };
        let (plain, rolled) = (image(base), image(with));
        let recipe = DevelopmentRecipe::default();
        assert_eq!(
            plain.display_pixel(0, &recipe),
            rolled.display_pixel(0, &recipe)
        );
        let placed = with.place([4.0, 3.2, 2.0]);
        let expected = highlight_shoulder(placed, 0.8).map(|v| {
            let x = srgb_encode(v);
            x + (x * x * (3.0 - 2.0 * x) - x) * 0.55
        });
        let got = rolled.display_pixel(2, &recipe);
        assert!(
            got.iter().zip(expected).all(|(a, b)| (a - b).abs() < 1e-6),
            "{got:?}"
        );
        // Just over white: clipped without the shoulder, below white with it.
        assert!(plain.display_pixel(1, &recipe)[0] >= 1.0);
        assert!(rolled.display_pixel(1, &recipe)[0] < 0.999);
        assert_eq!(
            rolled.developed_pixel(2, &recipe),
            plain.developed_pixel(2, &recipe)
        );
        assert!(!serde_json::to_string(&base).unwrap().contains("shoulder"));
        let back: DisplayBaseline =
            serde_json::from_str(&serde_json::to_string(&with).unwrap()).unwrap();
        assert_eq!(back, with);
    }

    /// D1 (finish.md): a saturated blue of non-positive luminance is placed
    /// and finished as a colour, not black, with the knee at the identity, in
    /// every output space and in the HDR blend; the placement and the blend
    /// are unchanged, bit for bit, wherever no channel is negative.
    #[test]
    fn a_blue_of_non_positive_luminance_is_not_rendered_black() {
        use crate::OutputColorSpace::{DisplayP3, Rec2020, Srgb};
        use crate::gamut::gamut_map;
        let v = [-0.147f32, -0.006, 0.353];
        assert!(
            crate::recipe::luma(v) < 0.0,
            "fixture has a positive luminance"
        );
        for space in [Srgb, DisplayP3, Rec2020] {
            for g in [1e-4f32, 0.01, 0.3, 1.0, 2.5, 40.0, 1e4] {
                let out = gamut_map(space.convert_from_linear_srgb(v.map(|c| c * g)), space);
                assert!(out[2] > 0.0, "{space:?} gain {g}: {out:?}");
            }
            let hdr = crate::avif::hdr_gamut(
                space.convert_from_linear_srgb(v.map(|c| c * 300.0)),
                1000.0,
                space,
            );
            assert!(hdr[2] > 0.0, "{space:?} HDR: {hdr:?}");
        }
        let baseline = DisplayBaseline {
            black: 0.00009,
            white: 0.39191,
            contrast: 0.55,
            exposure_gain: 1.0,
            shoulder: Some(0.85),
        };
        let placed = baseline.place(v);
        assert!(placed[2] > 0.0, "{placed:?}");
        let image = LinearImage {
            width: 1,
            height: 1,
            pixels: v.to_vec(),
            origin: ImageOrigin::SceneLinear,
            baseline: Some(baseline),
            baked_recipe: None,
        };
        let recipe = DevelopmentRecipe::default();
        let shown = image.display_sample(v, [0.5, 0.5], &recipe.prepare(), &GamutKnee::IDENTITY);
        assert!(
            shown[2] > 0.0,
            "SDR view with the knee at identity: {shown:?}"
        );
        // No positive channel: still black.
        assert_eq!(baseline.place([-0.01, -0.002, 0.0]), [0.0; 3]);
        // The rule before D1, for the identity check below.
        let old = |c: [f32; 3]| {
            let l = crate::recipe::luma(c).max(0.0);
            if l <= 0.0 {
                return [0.0; 3];
            }
            let s = 1.0 / (baseline.white - baseline.black);
            let y = (l - baseline.black) * s;
            let soft = 0.5 * (y + (y * y + 0.004 * 0.004).sqrt());
            let gain = (soft / l).min(s) * baseline.exposure_gain;
            c.map(|x| x * gain)
        };
        let steps = [
            0.0f32,
            f32::MIN_POSITIVE,
            1e-30,
            1e-7,
            3e-5,
            0.00009,
            0.004,
            0.0722,
            0.25,
            0.5,
            1.0,
            3.7,
            1e6,
        ];
        for &r in &steps {
            for &g in &steps {
                for &b in &steps {
                    let c = [r, g, b];
                    let bits = |p: [f32; 3]| p.map(f32::to_bits);
                    assert_eq!(bits(baseline.place(c)), bits(old(c)), "{c:?}");
                }
            }
        }
    }
}

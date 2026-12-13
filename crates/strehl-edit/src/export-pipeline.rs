//! Export as stages: develop -> f32 buffer -> resize -> output sharpening ->
//! scale bar -> encode.
//!
//! With no stage requested the development is fused into the encoder's loop,
//! exactly as before P7, so option-free exports keep their bytes and their
//! memory (`tests/export-freeze.rs`). With a stage, the photograph is first
//! developed into an f32 buffer of output values; linear stages convert it to
//! linear light in the output primaries once.
use crate::{
    Crop, DevelopmentRecipe, ExportSettings, LinearImage, OutputColorSpace, PreparedRecipe,
    ScaleBarStyle,
    color::decode_srgb,
    export::check_cancel,
    gamut::GamutKnee,
    image::srgb_encode,
    resample::{Resize, catmull_rom, resize_rgb, resize_tent},
    scale_bar::{Burn, ScaleBarReport, burn_scale_bar, scale_bar_font},
    sharpen::{Coding, hold_local_range, sharpen},
};
use anyhow::{Result, ensure};
use rayon::prelude::*;
use std::sync::atomic::AtomicBool;

/// How output pixels map to the photograph.
#[derive(Clone, Copy)]
pub(crate) enum Geometry {
    Full,
    /// An unturned crop: output pixel (x, y) is source pixel (x0 + x, y0 + y).
    Window {
        x0: u32,
        y0: u32,
    },
    /// A straightened crop, sampled with Catmull-Rom in linear light.
    Turned {
        centre: [f64; 2],
        cos: f64,
        sin: f64,
        half: [f64; 2],
    },
}

pub(crate) struct Layout {
    pub geometry: Geometry,
    /// Size after the crop, before any resize.
    pub developed: [u32; 2],
    /// Final size.
    pub output: [u32; 2],
}

impl Layout {
    pub fn new(image: &LinearImage, crop: Option<&Crop>, resize: Option<&Resize>) -> Result<Self> {
        let (geometry, developed) = match crop {
            None => (Geometry::Full, [image.width, image.height]),
            Some(crop) => {
                crop.validate()?;
                ensure!(
                    crop.fits(image.width, image.height),
                    "the straightened crop extends past the photograph; shrink it to fit"
                );
                let size = crop.output_size(image.width, image.height);
                if crop.angle_deg == 0.0 {
                    let [x0, y0, ..] = crop.pixel_rect(image.width, image.height);
                    (Geometry::Window { x0, y0 }, size)
                } else {
                    let centre = [
                        (f64::from(crop.min[0]) + f64::from(crop.max[0]))
                            * 0.5
                            * f64::from(image.width),
                        (f64::from(crop.min[1]) + f64::from(crop.max[1]))
                            * 0.5
                            * f64::from(image.height),
                    ];
                    let (sin, cos) = f64::from(crop.angle_deg).to_radians().sin_cos();
                    (
                        Geometry::Turned {
                            centre,
                            cos,
                            sin,
                            half: size.map(|n| f64::from(n) * 0.5),
                        },
                        size,
                    )
                }
            }
        };
        let output = resize
            .and_then(|r| r.target(developed))
            .unwrap_or(developed);
        Ok(Self {
            geometry,
            developed,
            output,
        })
    }

    /// Source sample and full-photograph coordinate for a developed pixel.
    #[inline]
    pub fn sample(&self, image: &LinearImage, x: u32, y: u32) -> ([f32; 3], [f32; 2]) {
        match self.geometry {
            Geometry::Full => image.raw_uv(y as usize * image.width as usize + x as usize),
            Geometry::Window { x0, y0 } => {
                image.raw_uv((y0 + y) as usize * image.width as usize + (x0 + x) as usize)
            }
            Geometry::Turned {
                centre,
                cos,
                sin,
                half,
            } => {
                let d = [f64::from(x) + 0.5 - half[0], f64::from(y) + 0.5 - half[1]];
                let p = [
                    centre[0] + cos * d[0] - sin * d[1],
                    centre[1] + sin * d[0] + cos * d[1],
                ];
                let raw = catmull_rom(
                    &image.pixels,
                    image.width,
                    image.height,
                    p[0] - 0.5,
                    p[1] - 0.5,
                );
                (
                    raw,
                    [
                        (p[0] / f64::from(image.width)) as f32,
                        (p[1] / f64::from(image.height)) as f32,
                    ],
                )
            }
        }
    }

    /// Source pixel index for a developed pixel, for masks (nearest).
    pub fn nearest(&self, image: &LinearImage, x: u32, y: u32) -> usize {
        let (w, h) = (image.width as usize, image.height as usize);
        match self.geometry {
            Geometry::Full => y as usize * w + x as usize,
            Geometry::Window { x0, y0 } => (y0 + y) as usize * w + (x0 + x) as usize,
            Geometry::Turned {
                centre,
                cos,
                sin,
                half,
            } => {
                let d = [f64::from(x) + 0.5 - half[0], f64::from(y) + 0.5 - half[1]];
                let px = (centre[0] + cos * d[0] - sin * d[1]).floor() as i64;
                let py = (centre[1] + sin * d[0] + cos * d[1]).floor() as i64;
                py.clamp(0, h as i64 - 1) as usize * w + px.clamp(0, w as i64 - 1) as usize
            }
        }
    }

    pub fn resized(&self) -> bool {
        self.output != self.developed
    }

    /// The full-photograph coordinate of a continuous developed position
    /// (`x + 0.5, y + 0.5` is the centre of developed pixel `(x, y)`, where
    /// this equals [`Self::sample`]'s coordinate).
    pub fn uv_at(&self, image: &LinearImage, dx: f64, dy: f64) -> [f32; 2] {
        let (w, h) = (f64::from(image.width), f64::from(image.height));
        match self.geometry {
            Geometry::Full => [(dx / w) as f32, (dy / h) as f32],
            Geometry::Window { x0, y0 } => [
                ((f64::from(x0) + dx) / w) as f32,
                ((f64::from(y0) + dy) / h) as f32,
            ],
            Geometry::Turned {
                centre,
                cos,
                sin,
                half,
            } => {
                let d = [dx - half[0], dy - half[1]];
                [
                    ((centre[0] + cos * d[0] - sin * d[1]) / w) as f32,
                    ((centre[1] + sin * d[0] + cos * d[1]) / h) as f32,
                ]
            }
        }
    }
}

/// What a developed value means.
#[derive(Clone, Copy, PartialEq)]
pub(crate) enum Domain {
    /// sRGB-coded display values in the output primaries, 0..1, brought
    /// into the gamut by the photograph's knee for that space (plan GT3).
    Sdr(OutputColorSpace, GamutKnee),
    /// Absolute light in the output primaries, nits, unclamped.
    Hdr(OutputColorSpace, f32),
}

impl Domain {
    pub fn space(self) -> OutputColorSpace {
        match self {
            Self::Sdr(s, _) | Self::Hdr(s, _) => s,
        }
    }
}

/// The SDR value of one source sample in `space`. sRGB is the display view
/// itself; a wider space develops the same linear value, converts it to its
/// primaries and brings it into that gamut there, so colour the sRGB gamut
/// cannot hold survives (before GT3 the wider spaces were converted from the
/// sRGB-clipped view and so never left the sRGB gamut).
#[inline]
pub(crate) fn sdr_value(
    image: &LinearImage,
    recipe: &PreparedRecipe<'_>,
    space: OutputColorSpace,
    knee: &GamutKnee,
    raw: [f32; 3],
    uv: [f32; 2],
) -> [f32; 3] {
    if space == OutputColorSpace::Srgb {
        return image.display_sample(raw, uv, recipe, knee);
    }
    let v = space.convert_from_linear_srgb(image.display_linear(raw, uv, recipe));
    image.display_finish(v, knee, space)
}

#[inline]
pub(crate) fn develop_value(
    image: &LinearImage,
    recipe: &PreparedRecipe<'_>,
    domain: Domain,
    raw: [f32; 3],
    uv: [f32; 2],
) -> [f32; 3] {
    match domain {
        Domain::Sdr(space, knee) => sdr_value(image, recipe, space, &knee, raw, uv),
        Domain::Hdr(space, white) => space
            .convert_from_linear_srgb(image.developed_sample(raw, uv, recipe))
            .map(|v| v * white),
    }
}

/// Stages beyond development that the settings and recipe ask for.
pub(crate) struct Stages {
    pub filter: crate::ResizeFilter,
    pub sharpen: Option<crate::OutputSharpening>,
    pub scale_bar: Option<(crate::ScaleBar, f64)>,
    /// A reduced export resized in scene-linear light before development
    /// (`STREHL_RESIZE_ORDER=linear-first`, frontier plan D5). False keeps
    /// today's order and bytes: develop, then resize in display light.
    pub linear_first: bool,
}

/// The unsharp mask that brings the tent's transfer to the Mitchell
/// filter's, which a reduced export has today (DERIVED,
/// `experiments/frontier-impl-2026-12-10/finish-export/mtf.py`: at reduction
/// 3.7, 0.125 / 0.25 / 0.375 cycles per output pixel, Mitchell 0.964 / 0.846
/// / 0.637, the tent with it 0.966 / 0.852 / 0.662). Not cored: it stands in
/// for a resize filter, which has no threshold. The output sharpening the
/// settings ask for runs after it, as after Mitchell.
const TENT_COMPENSATION: crate::OutputSharpening = crate::OutputSharpening {
    amount: 0.1,
    radius_px: 0.8,
    threshold: 0.0,
};

impl Stages {
    pub fn new(
        recipe: &DevelopmentRecipe,
        settings: &ExportSettings,
        layout: &Layout,
        um_per_px: Option<f64>,
    ) -> Result<Self> {
        let scale_bar = match (settings.scale_bar, recipe.scale_bar.filter(|b| b.enabled)) {
            (true, Some(bar)) => {
                let um = um_per_px.ok_or_else(|| {
                    anyhow::anyhow!(
                        "this export burns in a scale bar, but the subject has no scale calibration"
                    )
                })?;
                ensure!(
                    um.is_finite() && um > 0.0,
                    "the scale calibration must be a positive number of micrometres per pixel"
                );
                // Output pixels after crop are source pixels; a resize widens them.
                let per_output = um * f64::from(layout.developed[0]) / f64::from(layout.output[0]);
                Some((bar, per_output))
            }
            _ => None,
        };
        Ok(Self {
            filter: settings.resize.map(|r| r.filter).unwrap_or_default(),
            sharpen: settings.sharpen,
            scale_bar,
            linear_first: layout.resized() && crate::finish_switches::resize_linear_first(),
        })
    }

    pub fn any(&self, layout: &Layout) -> bool {
        layout.resized() || self.sharpen.is_some() || self.scale_bar.is_some()
    }
}

/// A developed photograph in memory.
pub(crate) struct Buffer {
    pub size: [u32; 2],
    pub pixels: Vec<f32>,
    /// False: SDR values are still sRGB-coded. HDR is always linear.
    pub linear: bool,
    pub alpha: Option<Vec<u8>>,
}

pub(crate) struct StageReport {
    pub scale_bar: Option<ScaleBarReport>,
    pub sharpened: bool,
    /// Resized in scene-linear light before development (D5).
    pub linear_first: bool,
}

/// Develop every output pixel into a buffer.
pub(crate) fn develop_buffer(
    image: &LinearImage,
    recipe: &PreparedRecipe<'_>,
    domain: Domain,
    layout: &Layout,
    coverage: Option<&[u8]>,
    cancel: &AtomicBool,
) -> Result<Buffer> {
    let [w, h] = layout.developed;
    let mut pixels = vec![0.0f32; w as usize * h as usize * 3];
    pixels
        .par_chunks_mut(w as usize * 3)
        .enumerate()
        .try_for_each(|(y, row)| -> Result<()> {
            check_cancel(cancel)?;
            for (x, out) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                let (raw, uv) = layout.sample(image, x as u32, y as u32);
                let p = develop_value(image, recipe, domain, raw, uv);
                ensure!(
                    p.iter().all(|v| v.is_finite()),
                    "development produced non-finite output samples"
                );
                *out = p;
            }
            Ok(())
        })?;
    let alpha = coverage.map(|mask| {
        (0..h)
            .flat_map(|y| (0..w).map(move |x| (x, y)))
            .map(|(x, y)| mask[layout.nearest(image, x, y)])
            .collect()
    });
    Ok(Buffer {
        size: layout.developed,
        pixels,
        linear: matches!(domain, Domain::Hdr(..)),
        alpha,
    })
}

/// Develop a reduced export in the order of frontier plan D5: the master's
/// samples (after heals, backdrop and glints, so the keyed ground is already
/// black) are reduced in scene-linear light with the tent, and each output
/// pixel is then developed from its reduced sample at its own centre. A glint
/// keeps the light it carries into the reduced pixel, where developing first
/// would have compressed it before averaging.
pub(crate) fn develop_reduced(
    image: &LinearImage,
    recipe: &PreparedRecipe<'_>,
    domain: Domain,
    layout: &Layout,
    cancel: &AtomicBool,
) -> Result<Buffer> {
    let [dw, dh] = layout.developed;
    let [ow, oh] = layout.output;
    // The developed (cropped and straightened) samples, before development.
    let gathered;
    let source: &[f32] = match layout.geometry {
        Geometry::Full => &image.pixels,
        _ => {
            let mut raw = vec![0.0f32; dw as usize * dh as usize * 3];
            raw.par_chunks_mut(dw as usize * 3)
                .enumerate()
                .try_for_each(|(y, row)| -> Result<()> {
                    check_cancel(cancel)?;
                    for (x, out) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                        *out = layout.sample(image, x as u32, y as u32).0;
                    }
                    Ok(())
                })?;
            gathered = raw;
            &gathered
        }
    };
    let mut pixels = resize_tent(source, layout.developed, layout.output, cancel)?;
    let scale = [f64::from(dw) / f64::from(ow), f64::from(dh) / f64::from(oh)];
    pixels
        .par_chunks_mut(ow as usize * 3)
        .enumerate()
        .try_for_each(|(y, row)| -> Result<()> {
            check_cancel(cancel)?;
            let dy = (y as f64 + 0.5) * scale[1];
            for (x, out) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                let uv = layout.uv_at(image, (x as f64 + 0.5) * scale[0], dy);
                let p = develop_value(image, recipe, domain, *out, uv);
                ensure!(
                    p.iter().all(|v| v.is_finite()),
                    "development produced non-finite output samples"
                );
                *out = p;
            }
            Ok(())
        })?;
    Ok(Buffer {
        size: [ow, oh],
        pixels,
        linear: matches!(domain, Domain::Hdr(..)),
        alpha: None,
    })
}

impl Buffer {
    fn make_linear(&mut self) {
        if !self.linear {
            self.pixels
                .par_iter_mut()
                .for_each(|v| *v = decode_srgb(*v));
            self.linear = true;
        }
    }

    /// sRGB-coded values for SDR encoders.
    pub fn coded(&self, index: usize) -> [f32; 3] {
        let p = &self.pixels[index * 3..index * 3 + 3];
        if self.linear {
            [srgb_encode(p[0]), srgb_encode(p[1]), srgb_encode(p[2])]
        } else {
            [p[0], p[1], p[2]]
        }
    }
}

/// Resize, sharpen and burn in the scale bar, in that order.
pub(crate) fn run_stages(
    buffer: &mut Buffer,
    layout: &Layout,
    stages: &Stages,
    domain: Domain,
    cancel: &AtomicBool,
) -> Result<StageReport> {
    if layout.resized() && !stages.linear_first {
        ensure!(
            buffer.alpha.is_none(),
            "transparent coverage cannot be resized yet; export it at full size"
        );
        buffer.make_linear();
        buffer.pixels = resize_rgb(
            &buffer.pixels,
            buffer.size,
            layout.output,
            stages.filter,
            cancel,
        )?;
        buffer.size = layout.output;
    }
    ensure!(
        buffer.size == layout.output,
        "the developed buffer does not have the export's size"
    );
    let space = domain.space();
    let coding = match domain {
        Domain::Sdr(..) => Coding::Srgb,
        Domain::Hdr(..) => Coding::Pq,
    };
    let mut sharpened = false;
    // Linear-first (D5): the tent's compensation, then the settings' own
    // sharpening, both held inside the unsharpened picture's local range.
    let held = if stages.linear_first {
        buffer.make_linear();
        let reference = buffer.pixels.clone();
        sharpen(
            &mut buffer.pixels,
            buffer.size,
            &TENT_COMPENSATION,
            coding,
            |p| space.luminance(p),
            cancel,
        )?;
        Some(reference)
    } else {
        None
    };
    if let Some(settings) = stages.sharpen.as_ref().filter(|s| s.amount > 0.0) {
        buffer.make_linear();
        sharpen(
            &mut buffer.pixels,
            buffer.size,
            settings,
            coding,
            |p| space.luminance(p),
            cancel,
        )?;
        sharpened = true;
    }
    if let Some(reference) = held {
        hold_local_range(&mut buffer.pixels, &reference, buffer.size, cancel)?;
    }
    let mut scale_bar = None;
    if let Some((bar, um_per_px)) = &stages.scale_bar {
        buffer.make_linear();
        let level = match domain {
            Domain::Sdr(..) => 1.0,
            Domain::Hdr(_, white) => white,
        };
        let colour = match bar.style {
            ScaleBarStyle::Light => [level; 3],
            ScaleBarStyle::Dark => [0.0; 3],
        };
        let font = scale_bar_font();
        let mut burn = Burn {
            pixels: &mut buffer.pixels,
            alpha: buffer.alpha.as_deref_mut(),
            size: buffer.size,
        };
        scale_bar = Some(burn_scale_bar(
            &mut burn,
            bar,
            *um_per_px,
            colour,
            font.as_ref(),
        )?);
    }
    ensure!(
        buffer.pixels.iter().all(|v| v.is_finite()),
        "export stages produced non-finite output samples"
    );
    Ok(StageReport {
        scale_bar,
        sharpened,
        linear_first: stages.linear_first,
    })
}

#[cfg(test)]
#[path = "export-linear-first-tests.rs"]
mod linear_first_tests;

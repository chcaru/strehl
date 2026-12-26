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
    layers::Layers,
    plate::PlateMap,
    resample::{Resize, catmull_rom, resize_rgb},
    scale_bar::{Burn, ScaleBarReport, burn_scale_bar, scale_bar_font},
    sharpen::{Coding, sharpen},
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
    /// A plate: a frame a crop cannot express. What lies past the photograph
    /// is the sample 0, 0, 0, the ground key's own black.
    Plate(PlateMap),
}

pub(crate) struct Layout {
    pub geometry: Geometry,
    /// Size after the crop, before any resize.
    pub developed: [u32; 2],
    /// Final size.
    pub output: [u32; 2],
    /// The developed pixels the photograph fills, `[x0, y0, x1, y1)`, when a
    /// frame passes its edge squarely. The resize and the sharpening then end
    /// at that edge, as they do for a frame that stops there, so black beside
    /// the photograph never changes a pixel of it. `None` everywhere else.
    pub photo: Option<[u32; 4]>,
}

impl Layout {
    /// The recipe's frame: its plate, else its crop, else the photograph.
    pub fn for_recipe(
        image: &LinearImage,
        recipe: &DevelopmentRecipe,
        resize: Option<&Resize>,
    ) -> Result<Self> {
        let Some(plate) = &recipe.plate else {
            return Self::new(image, recipe.crop.as_ref(), resize);
        };
        plate.check(image.width, image.height)?;
        let developed = plate.output_size(image.width, image.height);
        let map = plate.map(image.width, image.height);
        Ok(Self {
            geometry: Geometry::Plate(map),
            developed,
            output: resize
                .and_then(|r| r.target(developed))
                .unwrap_or(developed),
            photo: map.photo_area(image.width, image.height, developed),
        })
    }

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
            photo: None,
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
            Geometry::Plate(map) => plate_sample(image, map, x, y),
        }
    }

    /// The layers after the curve over a developed pixel. What a plate adds past
    /// the photograph has none, and HDR has no place for them.
    #[inline]
    pub fn over(
        &self,
        layers: &Layers,
        image: &LinearImage,
        domain: Domain,
        [x, y]: [u32; 2],
        uv: [f32; 2],
        p: [f32; 3],
    ) -> [f32; 3] {
        match domain {
            Domain::Sdr(space, _) if !layers.is_empty() && self.nearest(image, x, y).is_some() => {
                layers.over_display(p, uv, space)
            }
            _ => p,
        }
    }

    /// The mask's value for a developed pixel (nearest). What a plate adds
    /// past the photograph is opaque.
    pub fn covered(&self, image: &LinearImage, mask: &[u8], x: u32, y: u32) -> u8 {
        self.nearest(image, x, y).map_or(255, |i| mask[i])
    }

    /// Source pixel index for a developed pixel, for masks (nearest); `None`
    /// past the photograph.
    fn nearest(&self, image: &LinearImage, x: u32, y: u32) -> Option<usize> {
        let (w, h) = (image.width as usize, image.height as usize);
        match self.geometry {
            Geometry::Full => Some(y as usize * w + x as usize),
            Geometry::Window { x0, y0 } => Some((y0 + y) as usize * w + (x0 + x) as usize),
            Geometry::Turned {
                centre,
                cos,
                sin,
                half,
            } => {
                let d = [f64::from(x) + 0.5 - half[0], f64::from(y) + 0.5 - half[1]];
                let px = (centre[0] + cos * d[0] - sin * d[1]).floor() as i64;
                let py = (centre[1] + sin * d[0] + cos * d[1]).floor() as i64;
                Some(py.clamp(0, h as i64 - 1) as usize * w + px.clamp(0, w as i64 - 1) as usize)
            }
            Geometry::Plate(map) => {
                let [px, py] = match map {
                    PlateMap::Placed {
                        x0,
                        y0,
                        frame,
                        turns,
                    } => PlateMap::placed(x0, y0, frame, turns, i64::from(x), i64::from(y)),
                    PlateMap::Tilted { .. } => tilted(map, x, y).map(|v| v.floor() as i64),
                };
                ((0..w as i64).contains(&px) && (0..h as i64).contains(&py))
                    .then(|| py as usize * w + px as usize)
            }
        }
    }

    /// [`Self::photo`] on the final picture's pixels.
    fn photo_output(&self) -> Option<[u32; 4]> {
        let area = self.photo?;
        let [x0, x1] =
            crate::resample::resized_span([area[0], area[2]], self.developed[0], self.output[0]);
        let [y0, y1] =
            crate::resample::resized_span([area[1], area[3]], self.developed[1], self.output[1]);
        Some([x0, y0, x1, y1])
    }

    pub fn resized(&self) -> bool {
        self.output != self.developed
    }
}

/// The photograph position under the centre of a tilted plate's pixel.
#[inline]
fn tilted(map: PlateMap, x: u32, y: u32) -> [f64; 2] {
    let PlateMap::Tilted {
        centre,
        cos,
        sin,
        half,
        turns,
    } = map
    else {
        return [f64::NAN; 2];
    };
    let d = crate::plate::unturn(
        [f64::from(x) + 0.5 - half[0], f64::from(y) + 0.5 - half[1]],
        turns,
    );
    [
        centre[0] + cos * d[0] - sin * d[1],
        centre[1] + sin * d[0] + cos * d[1],
    ]
}

/// A plate's sample. The kernel repeats the photograph's edge pixels, as a
/// crop's does, so a pixel of the photograph is the same whether the frame
/// stops at the edge or goes past it; the edge itself is one pixel of ramp
/// into black. The coordinate stays on the photograph, so the look at the
/// edge carries on into the added black.
#[inline]
fn plate_sample(image: &LinearImage, map: PlateMap, x: u32, y: u32) -> ([f32; 3], [f32; 2]) {
    let size = [f64::from(image.width), f64::from(image.height)];
    let uv = |p: [f64; 2]| -> [f32; 2] {
        std::array::from_fn(|i| (p[i].clamp(0.5, size[i] - 0.5) / size[i]) as f32)
    };
    match map {
        PlateMap::Placed {
            x0,
            y0,
            frame,
            turns,
        } => {
            let [px, py] = PlateMap::placed(x0, y0, frame, turns, i64::from(x), i64::from(y));
            if (0..i64::from(image.width)).contains(&px)
                && (0..i64::from(image.height)).contains(&py)
            {
                image.raw_uv(py as usize * image.width as usize + px as usize)
            } else {
                ([0.0; 3], uv([px as f64 + 0.5, py as f64 + 0.5]))
            }
        }
        PlateMap::Tilted { .. } => {
            let p = tilted(map, x, y);
            let inside = (0..2)
                .map(|i| p[i].min(size[i] - p[i]) + 0.5)
                .fold(1.0f64, f64::min);
            if inside <= 0.0 {
                return ([0.0; 3], uv(p));
            }
            let mut raw = catmull_rom(
                &image.pixels,
                image.width,
                image.height,
                p[0] - 0.5,
                p[1] - 0.5,
            );
            if inside < 1.0 {
                raw = raw.map(|v| v * inside as f32);
                return (raw, uv(p));
            }
            (raw, [(p[0] / size[0]) as f32, (p[1] / size[1]) as f32])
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
}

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
}

/// Develop every output pixel into a buffer.
pub(crate) fn develop_buffer(
    image: &LinearImage,
    recipe: &PreparedRecipe<'_>,
    domain: Domain,
    layout: &Layout,
    layers: &Layers,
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
                let p = layout.over(layers, image, domain, [x as u32, y as u32], uv, p);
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
            .map(|(x, y)| layout.covered(image, mask, x, y))
            .collect()
    });
    Ok(Buffer {
        size: layout.developed,
        pixels,
        linear: matches!(domain, Domain::Hdr(..)),
        alpha,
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
    if layout.resized() {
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
            layout.photo,
            cancel,
        )?;
        buffer.size = layout.output;
    }
    let space = domain.space();
    let mut sharpened = false;
    if let Some(settings) = stages.sharpen.as_ref().filter(|s| s.amount > 0.0) {
        buffer.make_linear();
        let coding = match domain {
            Domain::Sdr(..) => Coding::Srgb,
            Domain::Hdr(..) => Coding::Pq,
        };
        sharpen(
            &mut buffer.pixels,
            buffer.size,
            settings,
            coding,
            layout.photo_output(),
            |p| space.luminance(p),
            cancel,
        )?;
        sharpened = true;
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
    })
}

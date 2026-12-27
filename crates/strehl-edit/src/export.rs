//! Color-managed exports. Settings belong to the export, not the development recipe.
use crate::{
    DevelopmentRecipe, ExportDateTime, ExportMetadata, GamutKnee, ImageOrigin, LayerPlace,
    LinearImage, OutputColorSpace, OutputSharpening, Resize,
    export_pipeline::{
        Buffer, Domain, Layout, StageReport, Stages, develop_buffer, run_stages, sdr_value,
    },
    layers::{Layers, with_marks},
    metadata,
    scale_bar::ScaleBarReport,
};
use anyhow::{Context, Result, ensure};
use image::ImageEncoder;
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use std::{
    borrow::Cow,
    io::{BufWriter, Write},
    path::Path,
    sync::atomic::{AtomicBool, Ordering},
};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, Default)]
#[serde(rename_all = "snake_case")]
pub enum ExportFormat {
    #[default]
    Avif,
    Tiff,
    Png,
    Jpeg,
}

fn is_false(value: &bool) -> bool {
    !*value
}

/// Every field added after the first five is omitted when unused, so settings
/// that use none of them serialize as before (catalog export history, agent
/// snapshot) and earlier builds read them.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct ExportSettings {
    pub format: ExportFormat,
    pub color_space: OutputColorSpace,
    pub hdr: bool,
    /// Highest supported codec quality is 100. JPEG/AVIF remain lossy.
    pub quality: u8,
    /// AV1 effort tradeoff: 0 is slowest, 10 is fastest. Can affect quality.
    pub speed: u8,
    /// Write the development recipe into a TIFF's ImageDescription. Off by
    /// default (implementation plan P0 item 11); nothing reads it back.
    #[serde(skip_serializing_if = "is_false")]
    pub embed_recipe: bool,
    /// Artist, copyright and description to write into the file.
    #[serde(skip_serializing_if = "ExportMetadata::is_empty")]
    pub metadata: ExportMetadata,
    /// Fit within a long edge, in linear light. Never enlarges.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub resize: Option<Resize>,
    /// Output sharpening after any resize (engineering ledger rules 9, 48).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub sharpen: Option<OutputSharpening>,
    /// Burn in the recipe's scale bar; needs the subject's calibration.
    #[serde(skip_serializing_if = "is_false")]
    pub scale_bar: bool,
    /// Write linear light (identity transfer, tagged with a linear profile)
    /// instead of the sRGB curve: the same colours, for print workflows.
    /// SDR TIFF only (plan GT3).
    #[serde(skip_serializing_if = "is_false")]
    pub linear: bool,
    /// Write the HDR export as one AVIF whose primary image is the SDR
    /// rendition (sRGB, coded as the plain SDR AVIF export codes it) with an
    /// ISO 21496-1 gain map that gives back the HDR rendition in
    /// `color_space` (lane d6-gainmap). AVIF and `hdr` only. Off by default.
    ///
    /// Never serialised (engineering ledger rule 56): every file that stores
    /// export settings (presets, the export history, a recovery copy) stays
    /// readable by older builds, whose settings refuse unknown fields. The
    /// desktop keeps the choice in files of its own beside those files
    /// (`strehl-ui`'s `gain-map-marks.rs`). Still read if present.
    #[serde(default, skip_serializing)]
    pub gain_map: bool,
}
impl Default for ExportSettings {
    fn default() -> Self {
        Self {
            format: ExportFormat::Avif,
            color_space: OutputColorSpace::Rec2020,
            hdr: true,
            quality: 100,
            speed: 6,
            embed_recipe: false,
            metadata: ExportMetadata::default(),
            resize: None,
            sharpen: None,
            scale_bar: false,
            linear: false,
            gain_map: false,
        }
    }
}
/// A PNG that was made elsewhere, with what the layers did to its light in its own
/// text, as an export has it. Without marks it is as it was.
pub fn png_with_marks(png: Vec<u8>, marks: &[String]) -> Result<Vec<u8>> {
    if marks.is_empty() {
        return Ok(png);
    }
    let words = crate::ExportMetadata {
        description: with_marks("", marks),
        ..Default::default()
    };
    let mut chunks = metadata::png_software_chunk();
    chunks.extend_from_slice(&metadata::png_xmp_chunk(&metadata::xmp_packet(
        &words, None,
    )?));
    let mut inserter = metadata::PngChunkInserter::new(Vec::new(), chunks);
    std::io::Write::write_all(&mut inserter, &png)?;
    inserter.finish()
}

impl ExportSettings {
    /// What the file will hold.
    pub fn light(&self) -> crate::FileLight {
        match (self.hdr, self.gain_map) {
            (false, _) => crate::FileLight::Sdr,
            (true, false) => crate::FileLight::Hdr,
            (true, true) => crate::FileLight::Both,
        }
    }

    /// The settings with the layers' marks in the file's description; `None`
    /// without a layer.
    fn marked(&self, recipe: &DevelopmentRecipe) -> Result<Option<Self>> {
        let marks = recipe.layer_words(self.light());
        if marks.is_empty() {
            return Ok(None);
        }
        let mut settings = self.clone();
        let text = with_marks(&settings.metadata.description, &marks);
        settings.metadata.description = text;
        settings
            .metadata
            .validate()
            .context("with the marks of the layers")?;
        Ok(Some(settings))
    }

    pub fn validate(&self) -> Result<()> {
        ensure!(
            (1..=100).contains(&self.quality),
            "export quality must be 1..100"
        );
        ensure!(self.speed <= 10, "AVIF speed must be 0..10");
        ensure!(
            !self.hdr || self.format == ExportFormat::Avif,
            "HDR export requires AVIF; TIFF, PNG and JPEG exports are SDR"
        );
        ensure!(
            !self.embed_recipe || self.format == ExportFormat::Tiff,
            "the development recipe can be written into TIFF exports only"
        );
        ensure!(
            !self.linear || (self.format == ExportFormat::Tiff && !self.hdr),
            "linear transfer is written into SDR TIFF exports only"
        );
        ensure!(
            !self.gain_map || (self.format == ExportFormat::Avif && self.hdr),
            "a gain map is written into HDR AVIF exports only"
        );
        self.metadata.validate()?;
        if let Some(resize) = &self.resize {
            resize.validate()?;
        }
        if let Some(sharpen) = &self.sharpen {
            sharpen.validate()?;
        }
        Ok(())
    }
}

/// Inputs an export needs beyond its settings: none of them is a setting a
/// preset can carry.
#[derive(Debug, Clone, Copy, Default)]
pub struct ExportExtras<'a> {
    /// Final binary coverage (0/255 per source pixel), kept as straight alpha.
    pub coverage: Option<&'a [u8]>,
    /// The subject's scale calibration, micrometres per source pixel.
    pub um_per_px: Option<f64>,
    /// Written as DateTime / xmp:CreateDate when given.
    pub date_time: Option<ExportDateTime>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExportReport {
    pub width: u32,
    pub height: u32,
    pub format: ExportFormat,
    pub color_space: OutputColorSpace,
    pub hdr: bool,
    pub bit_depth: u8,
    pub bytes: u64,
    pub hdr_metadata: Option<crate::HdrExportReport>,
    /// Size after the crop and before the resize, when a resize ran.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub resized_from: Option<[u32; 2]>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub crop: Option<crate::Crop>,
    /// The frame when it is a plate; it is in effect before `crop`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub plate: Option<crate::Plate>,
    #[serde(default, skip_serializing_if = "is_false")]
    pub sharpened: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub scale_bar: Option<ScaleBarReport>,
    /// Metadata containers written: `tiff-tags`, `xmp`, `exif`, `png-text`,
    /// `recipe`. PNG, JPEG and AVIF always carry the Strehl stamp (`png-text`
    /// and `xmp`, `exif` and `xmp`, `exif`); a TIFF's is its Software tag.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub metadata: Vec<String>,
    /// The gain map of a gain-map export (lane d6-gainmap).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub gain_map: Option<crate::GainMapReport>,
    /// What the layers in it did to the light; the file says it too.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub marks: Vec<String>,
    /// What the renders owe whose light those layers brought.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub owed: Vec<String>,
    /// Layers after the curve, which HDR has no place for.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub layers_left_out: Vec<String>,
    /// Those that the SDR picture of a file for both screens has, and its HDR one not.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub layers_only_in_sdr: Vec<String>,
}

pub(crate) fn check_cancel(cancel: &AtomicBool) -> Result<()> {
    ensure!(!cancel.load(Ordering::Relaxed), "export cancelled");
    Ok(())
}

/// Publish a complete new file, never replacing an existing name. Cancellation
/// is checked during development and before publication. Codec calls themselves
/// are not interruptible; their result is discarded if cancellation arrives.
pub fn export_image(
    path: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
    cancel: &AtomicBool,
) -> Result<ExportReport> {
    export_image_with(
        path,
        image,
        recipe,
        settings,
        &ExportExtras::default(),
        cancel,
    )
}

/// Preserve an explicit final binary coverage mask as straight alpha. This
/// mask is already the consumer's final support; export performs no erosion.
/// Formats without supported alpha delivery refuse before creating any file.
pub fn export_image_with_coverage(
    path: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
    cancel: &AtomicBool,
    coverage: Option<&[u8]>,
) -> Result<ExportReport> {
    let extras = ExportExtras {
        coverage,
        ..Default::default()
    };
    export_image_with(path, image, recipe, settings, &extras, cancel)
}

/// The full export: crop and straighten from the recipe, the neighbourhood
/// stage, resize, sharpening, scale bar and metadata from the settings.
pub fn export_image_with(
    path: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
    extras: &ExportExtras<'_>,
    cancel: &AtomicBool,
) -> Result<ExportReport> {
    export_image_inner(path, image, recipe, settings, extras, cancel, None)
}

/// [`export_image`] with a gain-map design other than the export's own. For
/// experiments that compare designs (lane d6-gainmap); the product does not
/// call it.
#[doc(hidden)]
pub fn export_image_with_gain_map_design(
    path: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
    design: crate::GainMapDesign,
) -> Result<ExportReport> {
    let cancel = AtomicBool::new(false);
    let extras = ExportExtras::default();
    export_image_inner(
        path,
        image,
        recipe,
        settings,
        &extras,
        &cancel,
        Some(design),
    )
}

fn export_image_inner(
    path: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
    extras: &ExportExtras<'_>,
    cancel: &AtomicBool,
    design: Option<crate::GainMapDesign>,
) -> Result<ExportReport> {
    check_cancel(cancel)?;
    settings.validate()?;
    image.validate()?;
    if let Some(mask) = extras.coverage {
        ensure!(
            mask.len() == image.width as usize * image.height as usize
                && mask.iter().all(|&v| v == 0 || v == 255),
            "Coverage must match the photograph and contain binary 0/255 support"
        );
        ensure!(
            matches!(settings.format, ExportFormat::Tiff | ExportFormat::Png) && !settings.hdr,
            "This photograph has transparent coverage. Choose SDR TIFF or PNG to preserve it; JPEG and AVIF delivery do not currently retain this mask"
        );
    }
    if let Some(date) = &extras.date_time {
        date.validate()?;
    }
    recipe.validate()?;
    recipe.refuse_without_layers([image.width, image.height])?;
    image.validate_source_repairs(recipe)?;
    // What the layers did to the light goes along, whoever asked for the file and
    // whatever text it was to have.
    let marked = settings.marked(recipe)?;
    let settings = marked.as_ref().unwrap_or(settings);
    ensure!(
        !settings.hdr || image.origin == ImageOrigin::SceneLinear,
        "HDR export requires a scene-linear master; a clipped SDR photograph cannot recover HDR"
    );
    ensure!(
        !path.try_exists()?,
        "destination already exists: {}",
        path.display()
    );
    let layout = Layout::for_recipe(image, recipe, settings.resize.as_ref())?;
    ensure!(
        extras.coverage.is_none() || !layout.resized(),
        "transparent coverage cannot be resized yet; export it at full size"
    );
    let stages = Stages::new(recipe, settings, &layout, extras.um_per_px)?;
    // The photograph's own knee (plan GT3), read before the neighbourhood
    // stage so the export matches the Develop view.
    let knee = GamutKnee::for_picture(image, settings.color_space);
    // Heals and backdrop run on the master's samples before development,
    // then Relief's gain when it is on.
    let staged = image.staged_for_finish(recipe, cancel)?;
    let source: Cow<'_, LinearImage> = staged.map_or(Cow::Borrowed(image), Cow::Owned);
    let layers = Layers::new(recipe, LayerPlace::After, [image.width, image.height]);
    let job = Job {
        image: &source,
        recipe,
        settings,
        extras,
        layout: &layout,
        layers: &layers,
        stages: &stages,
        knee,
        cancel,
    };
    let mut gain_map = None;
    let (hdr_metadata, staged, written) =
        if settings.format == ExportFormat::Avif && settings.gain_map {
            // The base's knee is the plain SDR export's: sRGB, from the master.
            let sdr_knee = GamutKnee::for_picture(image, OutputColorSpace::Srgb);
            let (report, staged, written, gain) = crate::avif_gainmap::export_gainmap_avif_job(
                path,
                &job,
                sdr_knee,
                design.unwrap_or_default(),
            )?;
            gain_map = Some(gain);
            (Some(report), staged, written)
        } else if settings.format == ExportFormat::Avif {
            let (report, staged, written) = crate::avif::export_avif_job(path, &job)?;
            (settings.hdr.then_some(report), staged, written)
        } else {
            let (staged, written) = save_sdr(path, &job)?;
            (None, staged, written)
        };
    Ok(ExportReport {
        width: layout.output[0],
        height: layout.output[1],
        format: settings.format,
        color_space: settings.color_space,
        hdr: settings.hdr,
        bit_depth: match settings.format {
            ExportFormat::Avif => 10,
            ExportFormat::Jpeg => 8,
            _ => 16,
        },
        bytes: path.metadata()?.len(),
        hdr_metadata,
        resized_from: layout.resized().then_some(layout.developed),
        crop: recipe.crop,
        plate: recipe.plate,
        sharpened: staged.as_ref().is_some_and(|s| s.sharpened),
        scale_bar: staged.and_then(|s| s.scale_bar),
        metadata: written,
        gain_map,
        marks: recipe.layer_marks(settings.light()),
        owed: recipe.layer_debts(settings.light()),
        layers_left_out: recipe.layers_left_out(settings.light()),
        layers_only_in_sdr: recipe.layers_only_in_sdr(settings.light()),
    })
}

/// The two renditions a gain-map export starts from, uncoded, at the output
/// size of `settings` (crop, resize, sharpening, scale bar): the SDR base's
/// sRGB-coded values and the HDR light in nits in `settings.color_space`,
/// row-major RGB. For reviews and experiments (lane d6-gainmap): the
/// reference a decoded file is measured against. The product does not call it.
#[doc(hidden)]
pub fn gain_map_renditions(
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
    settings: &ExportSettings,
) -> Result<([u32; 2], Vec<f32>, Vec<f32>)> {
    let settings = ExportSettings {
        format: ExportFormat::Avif,
        hdr: true,
        gain_map: true,
        ..settings.clone()
    };
    settings.validate()?;
    image.validate()?;
    recipe.validate()?;
    image.validate_source_repairs(recipe)?;
    let cancel = AtomicBool::new(false);
    let extras = ExportExtras::default();
    let layout = Layout::for_recipe(image, recipe, settings.resize.as_ref())?;
    let stages = Stages::new(recipe, &settings, &layout, None)?;
    let knee = GamutKnee::for_picture(image, settings.color_space);
    let sdr_knee = GamutKnee::for_picture(image, OutputColorSpace::Srgb);
    let staged = image.staged_for_finish(recipe, &cancel)?;
    let source: Cow<'_, LinearImage> = staged.map_or(Cow::Borrowed(image), Cow::Owned);
    let layers = Layers::new(recipe, LayerPlace::After, [image.width, image.height]);
    let job = Job {
        image: &source,
        recipe,
        settings: &settings,
        extras: &extras,
        layout: &layout,
        layers: &layers,
        stages: &stages,
        knee,
        cancel: &cancel,
    };
    let (base, hdr) = crate::avif_gainmap::renditions(&job, sdr_knee, false)?;
    match (base.values, hdr.values) {
        (Some(s), Some(h)) => Ok((layout.output, s, h)),
        _ => anyhow::bail!("a rendition was not kept"),
    }
}

/// One export's inputs, resolved.
pub(crate) struct Job<'a> {
    pub image: &'a LinearImage,
    pub recipe: &'a DevelopmentRecipe,
    pub settings: &'a ExportSettings,
    pub extras: &'a ExportExtras<'a>,
    pub layout: &'a Layout,
    /// Those after the curve.
    pub layers: &'a Layers,
    pub stages: &'a Stages,
    /// The SDR knee for the settings' space (plan GT3).
    pub knee: GamutKnee,
    pub cancel: &'a AtomicBool,
}

impl Job<'_> {
    /// The staged buffer when any stage runs; `None` for the fused path.
    pub(crate) fn staged_buffer(&self, domain: Domain) -> Result<Option<(Buffer, StageReport)>> {
        if !self.stages.any(self.layout) {
            return Ok(None);
        }
        let prepared = self.recipe.prepare();
        let coverage = self.extras.coverage;
        let mut buffer = develop_buffer(
            self.image,
            &prepared,
            domain,
            self.layout,
            self.layers,
            coverage,
            self.cancel,
        )?;
        let report = run_stages(&mut buffer, self.layout, self.stages, domain, self.cancel)?;
        Ok(Some((buffer, report)))
    }
}

/// The TIFF ImageDescription. Without a description and with the recipe
/// switch on, this is the exact pre-P7 text.
fn tiff_description(settings: &ExportSettings, recipe: &DevelopmentRecipe) -> Result<String> {
    let colour = format!(
        "{} primaries, D65, {} transfer",
        settings.color_space.label(),
        if settings.linear { "linear" } else { "sRGB" }
    );
    let described = metadata::ascii_text(&settings.metadata.description.replace('\n', " "));
    // A layer's pixels are not in the file, so its settings go without them: the
    // description names their marks, and the file reads in every build.
    if settings.embed_recipe && !recipe.layers.is_empty() {
        let layers: Vec<String> = recipe.layers.iter().map(crate::Layer::called).collect();
        let text = tiff_description(
            settings,
            &DevelopmentRecipe {
                layers: Vec::new(),
                ..recipe.clone()
            }
            .numbered(),
        )?;
        let layers = metadata::ascii_text(&layers.join("; "));
        return Ok(format!("{text}\nStrehl Layers: {layers}"));
    }
    // Relief is never in the recipe's JSON (lane relief): said beside it
    // when it is on, so the recipe written here is not taken for the whole.
    if settings.embed_recipe && recipe.relief > 0.0 {
        let text = tiff_description(
            settings,
            &DevelopmentRecipe {
                relief: 0.0,
                ..recipe.clone()
            },
        )?;
        let of = match recipe.relief_bare {
            true => ", measured on the subject without its covers and regions",
            false => "",
        };
        return Ok(format!("{text}\nStrehl Relief: {:.2}{of}", recipe.relief));
    }
    // A plate is not in the recipe's JSON either.
    if let Some(plate) = recipe.plate.filter(|_| settings.embed_recipe) {
        let text = tiff_description(
            settings,
            &DevelopmentRecipe {
                plate: None,
                ..recipe.clone()
            },
        )?;
        return Ok(format!(
            "{text}\nStrehl Plate: {}",
            serde_json::to_string(&plate)?
        ));
    }
    // Nor are the key areas.
    if settings.embed_recipe && !recipe.key_areas.is_empty() {
        let text = tiff_description(
            settings,
            &DevelopmentRecipe {
                key_areas: Vec::new(),
                ..recipe.clone()
            },
        )?;
        return Ok(format!(
            "{text}\nStrehl Key areas: {}",
            metadata::json_ascii(&recipe.key_areas)?
        ));
    }
    Ok(match (described.is_empty(), settings.embed_recipe) {
        (true, false) => colour,
        (true, true) => format!(
            "{colour}; Strehl development recipe: {}",
            metadata::json_ascii(recipe)?
        ),
        (false, false) => described,
        (false, true) => format!(
            "{described}\nStrehl development recipe: {}",
            metadata::json_ascii(recipe)?
        ),
    })
}

fn save_sdr(path: &Path, job: &Job<'_>) -> Result<(Option<StageReport>, Vec<String>)> {
    let settings = job.settings;
    let image = job.image;
    let [width, height] = job.layout.output;
    let domain = Domain::Sdr(settings.color_space, job.knee);
    // The 16-bit code of a coded value: the sRGB curve, or linear light.
    let code = |v: f32| {
        let v = v.clamp(0.0, 1.0);
        let v = if settings.linear {
            crate::color::decode_srgb(v)
        } else {
            v
        };
        (v * 65535.0 + 0.5) as u16
    };
    let (pixels, alpha, staged) = match job.staged_buffer(domain)? {
        Some((buffer, report)) => {
            let mut pixels = vec![0u16; buffer.pixels.len()];
            pixels
                .par_chunks_mut(buffer.size[0] as usize * 3)
                .enumerate()
                .for_each(|(y, row)| {
                    for (x, out) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                        let p = buffer.coded(y * buffer.size[0] as usize + x);
                        for c in 0..3 {
                            out[c] = code(p[c]);
                        }
                    }
                });
            (pixels, buffer.alpha, Some(report))
        }
        None => {
            // Fused: development straight into codes, as before P7.
            let prepared = job.recipe.prepare();
            let layout = job.layout;
            let mut pixels = vec![0u16; width as usize * height as usize * 3];
            pixels
                .par_chunks_mut(width as usize * 3)
                .enumerate()
                .try_for_each(|(y, row)| -> Result<()> {
                    check_cancel(job.cancel)?;
                    for (x, out) in row.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                        let (raw, uv) = layout.sample(image, x as u32, y as u32);
                        let p =
                            sdr_value(image, &prepared, settings.color_space, &job.knee, raw, uv);
                        let at = [x as u32, y as u32];
                        let p = layout.over(job.layers, image, domain, at, uv, p);
                        ensure!(
                            p.iter().all(|v| v.is_finite()),
                            "development produced non-finite output samples"
                        );
                        for c in 0..3 {
                            out[c] = code(p[c]);
                        }
                    }
                    Ok(())
                })?;
            let alpha = job.extras.coverage.map(|mask| {
                (0..height)
                    .flat_map(|y| (0..width).map(move |x| (x, y)))
                    .map(|(x, y)| layout.covered(image, mask, x, y))
                    .collect::<Vec<u8>>()
            });
            (pixels, alpha, None)
        }
    };
    let coverage = alpha.as_deref();
    let meta = &settings.metadata;
    let date = job.extras.date_time.as_ref();
    // Always built: it carries the Strehl stamp (`xmp:CreatorTool`).
    let xmp = metadata::xmp_packet(meta, date)?;
    let described = metadata::has_text(meta, date);
    let mut written = Vec::new();
    let profile = crate::icc::icc_output_v2(settings.color_space, settings.linear);
    crate::publish::new_file_checked(
        path,
        |file| {
            check_cancel(job.cancel)?;
            let mut buffered = BufWriter::new(file);
            match settings.format {
                ExportFormat::Tiff => {
                    use tiff::{
                        encoder::{TiffEncoder, colortype},
                        tags::Tag,
                    };
                    let description = tiff_description(settings, job.recipe)?;
                    let artist = metadata::ascii_text(&meta.artist);
                    let copyright = metadata::ascii_text(&meta.copyright);
                    let stamp = date.map(|d| d.tiff());
                    macro_rules! write_tiff {
                        ($color:ty, $data:expr) => {{
                            let mut encoder = TiffEncoder::new(&mut buffered)?;
                            let mut output = encoder.new_image::<$color>(width, height)?;
                            output
                                .encoder()
                                .write_tag(Tag::ImageDescription, description.as_str())?;
                            output
                                .encoder()
                                .write_tag(Tag::Software, "Strehl development v1")?;
                            output
                                .encoder()
                                .write_tag(Tag::IccProfile, crate::image::IccBytes(&profile))?;
                            if !artist.is_empty() {
                                output.encoder().write_tag(Tag::Artist, artist.as_str())?;
                            }
                            if !copyright.is_empty() {
                                output
                                    .encoder()
                                    .write_tag(Tag::Copyright, copyright.as_str())?;
                            }
                            if let Some(stamp) = &stamp {
                                output.encoder().write_tag(Tag::DateTime, stamp.as_str())?;
                            }
                            // Software (305) above is the TIFF's Strehl stamp,
                            // so the packet is written only with text or a date.
                            if described {
                                // TIFF tag 700, XMLPacket, as BYTE.
                                output
                                    .encoder()
                                    .write_tag(Tag::Unknown(700), xmp.as_slice())?;
                            }
                            if coverage.is_some() {
                                output
                                    .encoder()
                                    .write_tag(Tag::ExtraSamples, &[2_u16][..])?;
                            }
                            output.write_data($data)?;
                        }};
                    }
                    if let Some(mask) = coverage {
                        let rgba = rgba16(&pixels, mask);
                        write_tiff!(colortype::RGBA16, &rgba);
                    } else {
                        write_tiff!(colortype::RGB16, &pixels);
                    }
                    if described {
                        written.push("tiff-tags".to_owned());
                        written.push("xmp".to_owned());
                    }
                    if settings.embed_recipe {
                        written.push("recipe".to_owned());
                    }
                }
                ExportFormat::Png => {
                    let rgba = coverage.map(|mask| rgba16(&pixels, mask));
                    let bytes: Vec<u8> = rgba
                        .as_deref()
                        .unwrap_or(&pixels)
                        .iter()
                        .flat_map(|v| v.to_ne_bytes())
                        .collect();
                    let color = if coverage.is_some() {
                        image::ExtendedColorType::Rgba16
                    } else {
                        image::ExtendedColorType::Rgb16
                    };
                    let mut chunks = metadata::png_software_chunk();
                    chunks.extend_from_slice(&metadata::png_xmp_chunk(&xmp));
                    let mut inserter = metadata::PngChunkInserter::new(&mut buffered, chunks);
                    let mut encoder = image::codecs::png::PngEncoder::new(&mut inserter);
                    encoder.set_icc_profile(profile)?;
                    encoder.write_image(&bytes, width, height, color)?;
                    inserter.finish()?;
                    written.push("png-text".to_owned());
                    written.push("xmp".to_owned());
                }
                ExportFormat::Jpeg => {
                    // Dithered when STREHL_DITHER=tpdf (fix-finish-2026-12-09).
                    let dither = crate::finish_switches::dither_on();
                    let bytes: Vec<u8> = pixels
                        .iter()
                        .enumerate()
                        .map(|(i, &v)| {
                            let p = (i / 3) as u32;
                            crate::dither::code8_from16(v, p % width, p / width, dither)
                        })
                        .collect();
                    let mut inserter = metadata::JpegSegmentInserter::new(
                        &mut buffered,
                        metadata::jpeg_xmp_segment(&xmp)?,
                    );
                    let mut encoder = image::codecs::jpeg::JpegEncoder::new_with_quality(
                        &mut inserter,
                        settings.quality,
                    );
                    encoder.set_icc_profile(profile)?;
                    encoder.set_exif_metadata(metadata::exif_block(meta, date))?;
                    encoder.write_image(&bytes, width, height, image::ExtendedColorType::Rgb8)?;
                    inserter.finish()?;
                    written.push("exif".to_owned());
                    written.push("xmp".to_owned());
                }
                ExportFormat::Avif => unreachable!("AVIF has its own encoder"),
            }
            buffered
                .flush()
                .context("flushing completed image export")?;
            check_cancel(job.cancel)
        },
        || check_cancel(job.cancel),
    )?;
    Ok((staged, written))
}

fn rgba16(rgb: &[u16], coverage: &[u8]) -> Vec<u16> {
    rgb.as_chunks::<3>()
        .0
        .iter()
        .zip(coverage)
        .flat_map(|(p, &a)| [p[0], p[1], p[2], u16::from(a) * 257])
        .collect()
}

#[cfg(test)]
#[path = "export-coverage-tests.rs"]
mod coverage_tests;

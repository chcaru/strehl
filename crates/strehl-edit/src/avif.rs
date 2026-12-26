use crate::{
    DevelopmentRecipe, ExportSettings, ImageOrigin, LinearImage, OutputColorSpace,
    export_pipeline::{Domain, StageReport, develop_value},
    image::srgb_encode,
};
use anyhow::{Context as _, Result, bail, ensure};
use rav1e::prelude::*;
use rayon::prelude::*;
use serde::{Deserialize, Serialize};
use std::{
    io::Write,
    path::Path,
    sync::{Arc, atomic::AtomicBool},
};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HdrExportReport {
    pub width: u32,
    pub height: u32,
    pub bit_depth: u8,
    pub color_primaries: String,
    pub transfer: String,
    pub reference_white_nits: f32,
    pub peak_nits: f32,
    pub max_content_light_nits: u16,
    pub average_light_nits: u16,
    pub clipped_samples: u64,
    pub bytes: usize,
}

/// SMPTE ST 2084 inverse EOTF: absolute cd/m² to normalized PQ code.
pub fn pq_encode(nits: f32) -> f32 {
    let l = (nits.clamp(0.0, 10_000.0) / 10_000.0).powf(2610.0 / 16384.0);
    ((3424.0 / 4096.0 + (2413.0 / 128.0) * l) / (1.0 + (2392.0 / 128.0) * l)).powf(2523.0 / 32.0)
}

/// Inverse of `pq_encode`: normalized PQ code to absolute cd/m².
pub(crate) fn pq_decode(code: f32) -> f32 {
    let e = code.clamp(0.0, 1.0).powf(32.0 / 2523.0);
    let num = (e - 3424.0 / 4096.0).max(0.0);
    let den = 2413.0 / 128.0 - (2392.0 / 128.0) * e;
    10_000.0 * (num / den).powf(16384.0 / 2610.0)
}

/// Light in nits in `space`'s primaries brought inside `0..=peak` by the
/// smallest blend toward the grey of the same luminance (the SDR view's
/// [`crate::gamut::gamut_map`], scaled to the peak): hue and luminance are
/// kept where a per-channel clamp of a negative channel turns the hue
/// (`STREHL_HDR_GAMUT=blend`, fix-finish-2026-12-09; the audit of
/// 2026-12-08 found 0.6 to 11 % of visible samples clamped, p95 hue shift
/// 8 to 11 degrees). In range it is the identity.
#[inline]
pub(crate) fn hdr_gamut(lin: [f32; 3], peak: f32, space: OutputColorSpace) -> [f32; 3] {
    if lin.iter().all(|v| (0.0..=peak).contains(v)) {
        return lin;
    }
    crate::gamut::gamut_map(lin.map(|v| v / peak), space).map(|v| v * peak)
}

/// Encodes 10-bit 4:4:4 PQ BT.2020 using built-in rav1e. No external executable.
/// Both AV1 sequence header and AVIF nclx carry the same colorimetry.
pub fn export_hdr_avif(
    path: &Path,
    image: &LinearImage,
    recipe: &DevelopmentRecipe,
) -> Result<HdrExportReport> {
    crate::export_image(
        path,
        image,
        recipe,
        &ExportSettings {
            quality: recipe.hdr.quality,
            speed: recipe.hdr.speed,
            ..Default::default()
        },
        &AtomicBool::new(false),
    )?
    .hdr_metadata
    .context("HDR export produced no HDR report")
}

/// Pixels per AV1 tile requested from rav1e, and the most tiles requested.
const AVIF_TILE_PIXELS: u64 = 1 << 18;
const AVIF_MAX_TILES: u64 = 256;

/// Tiles to request for an image: one per `AVIF_TILE_PIXELS` (512 x 512),
/// at most `AVIF_MAX_TILES`. rav1e rounds up to a power-of-two grid and
/// clamps it to what the AV1 tile limits allow. The count depends on the
/// image alone, never on the machine, so the same export encodes to the
/// same bytes on any host.
pub(crate) fn avif_tiles(width: u32, height: u32) -> usize {
    (u64::from(width) * u64::from(height))
        .div_ceil(AVIF_TILE_PIXELS)
        .clamp(1, AVIF_MAX_TILES) as usize
}

/// Rows developed in parallel before the sequential statistics and coding,
/// which keep the pre-P7 row-major summation order.
const BAND_ROWS: usize = 64;

/// One colour image of an AVIF export, developed and (when asked) coded:
/// the plain AVIF export's whole pixel path, shared with the gain-map
/// export ([`crate::avif_gainmap`]), which also keeps the values.
pub(crate) struct ColorPass {
    /// The AV1 payload; empty when the pass did not encode.
    pub payload: Vec<u8>,
    /// The `av1C` record of the encoder that wrote `payload`.
    pub av1c: Vec<u8>,
    pub max_light: f32,
    pub sum_light: f64,
    pub clipped: u64,
    pub staged: Option<StageReport>,
    /// Row-major RGB of what was coded: sRGB-coded display values (SDR) or
    /// light in nits after the HDR gamut step (HDR). Only when kept.
    pub values: Option<Vec<f32>>,
}

/// The rav1e configuration of an export: one place, so the gain map's coder
/// follows the colour image's speed, quality and tiles.
pub(crate) fn encoder_config(settings: &ExportSettings, width: u32, height: u32) -> EncoderConfig {
    let mut config = EncoderConfig::with_speed_preset(settings.speed);
    config.width = width as usize;
    config.height = height as usize;
    config.bit_depth = 10;
    config.chroma_sampling = ChromaSampling::Cs444;
    config.pixel_range = PixelRange::Full;
    config.still_picture = true;
    // rav1e does not expose supported lossless coding at quantizer 0. Quality
    // 100 means its lowest supported lossy quantizer, not a lossless promise.
    config.quantizer = ((100 - usize::from(settings.quality)) * 255 / 100).max(1);
    config.min_quantizer = 0;
    // rav1e parallelises a still picture only across tiles, so the tiles
    // set the usable cores. A subject over a black ground loads tiles very
    // unequally; many small tiles keep every core busy to the end
    // (experiments/avif-encoder-2026-12-05: 60 MP, effort 10, 16 tiles on
    // 16 threads 557 s, 256 tiles on 32 threads 164 s, file +0.3 %).
    config.tiles = avif_tiles(width, height);
    config
}

pub(crate) fn color_pass(
    job: &crate::export::Job<'_>,
    encode: bool,
    keep_values: bool,
) -> Result<ColorPass> {
    use crate::export::check_cancel;
    let (settings, recipe, image, cancel) = (job.settings, job.recipe, job.image, job.cancel);
    let [width, height] = job.layout.output;
    let primaries = match settings.color_space {
        OutputColorSpace::Srgb => ColorPrimaries::BT709,
        OutputColorSpace::DisplayP3 => ColorPrimaries::SMPTE432,
        OutputColorSpace::Rec2020 => ColorPrimaries::BT2020,
    };
    let matrix = if settings.color_space == OutputColorSpace::Rec2020 {
        MatrixCoefficients::BT2020NCL
    } else {
        MatrixCoefficients::BT709
    };
    let transfer = if settings.hdr {
        TransferCharacteristics::SMPTE2084
    } else {
        TransferCharacteristics::SRGB
    };
    let mut config = encoder_config(settings, width, height);
    config.color_description = Some(ColorDescription {
        color_primaries: primaries,
        transfer_characteristics: transfer,
        matrix_coefficients: matrix,
    });
    let threads = std::thread::available_parallelism().map_or(1, usize::from);
    let mut context: Option<Context<u16>> = if encode {
        Some(
            Config::new()
                .with_encoder_config(config)
                .with_threads(threads)
                .new_context()
                .context("configuring built-in AVIF encoder")?,
        )
    } else {
        None
    };
    let domain = if settings.hdr {
        Domain::Hdr(settings.color_space, recipe.hdr.reference_white_nits)
    } else {
        Domain::Sdr(settings.color_space, job.knee)
    };
    let staged = job.staged_buffer(domain)?;
    let prepared = recipe.prepare();
    let mut frame = context.as_ref().map(|c| c.new_frame());
    let mut max_light = 0.0f32;
    let mut sum_light = 0.0f64;
    let mut clipped = 0u64;
    let (kr, kb) = settings.color_space.ycbcr_coefficients();
    let (w, h) = (width as usize, height as usize);
    let mut kept = keep_values.then(|| Vec::with_capacity(w * h * 3));
    let linear_sdr = !settings.hdr && staged.as_ref().is_some_and(|(b, _)| b.linear);
    let blend = crate::finish_switches::hdr_gamut_blend();
    let mut band = vec![0.0f32; w * 3 * BAND_ROWS.min(h)];
    for top in (0..h).step_by(BAND_ROWS) {
        check_cancel(cancel)?;
        let rows = BAND_ROWS.min(h - top);
        let values: &[f32] = match &staged {
            Some((buffer, _)) => &buffer.pixels[top * w * 3..(top + rows) * w * 3],
            None => {
                let layout = job.layout;
                band[..rows * w * 3]
                    .par_chunks_mut(w * 3)
                    .enumerate()
                    .for_each(|(r, line)| {
                        for (x, out) in line.as_chunks_mut::<3>().0.iter_mut().enumerate() {
                            let (raw, uv) = layout.sample(image, x as u32, (top + r) as u32);
                            let p = develop_value(image, &prepared, domain, raw, uv);
                            let at = [x as u32, (top + r) as u32];
                            *out = layout.over(job.layers, image, domain, at, uv, p);
                        }
                    });
                &band[..rows * w * 3]
            }
        };
        for r in 0..rows {
            let y = top + r;
            for x in 0..w {
                let v = &values[(r * w + x) * 3..(r * w + x) * 3 + 3];
                let p = if settings.hdr {
                    let lin = [v[0], v[1], v[2]];
                    ensure!(
                        lin.iter().all(|v| v.is_finite()),
                        "development produced non-finite HDR output samples"
                    );
                    clipped += lin
                        .iter()
                        .filter(|&&v| v < 0.0 || v > recipe.hdr.peak_nits)
                        .count() as u64;
                    let light = if blend {
                        hdr_gamut(lin, recipe.hdr.peak_nits, settings.color_space)
                    } else {
                        lin.map(|v| v.clamp(0.0, recipe.hdr.peak_nits))
                    };
                    max_light = max_light.max(light.into_iter().fold(0.0, f32::max));
                    sum_light += f64::from(settings.color_space.luminance(light));
                    if let Some(k) = kept.as_mut() {
                        k.extend_from_slice(&light);
                    }
                    light.map(pq_encode)
                } else if linear_sdr {
                    [srgb_encode(v[0]), srgb_encode(v[1]), srgb_encode(v[2])]
                } else {
                    [v[0], v[1], v[2]]
                };
                ensure!(
                    p.iter().all(|v| v.is_finite()),
                    "development produced non-finite output samples"
                );
                if !settings.hdr
                    && let Some(k) = kept.as_mut()
                {
                    k.extend_from_slice(&p);
                }
                let Some(frame) = frame.as_mut() else {
                    continue;
                };
                let yy = kr * p[0] + (1.0 - kr - kb) * p[1] + kb * p[2];
                // H.273 full-range 10-bit chroma has an integer 512 center, not
                // 0.5 * 1023. Round signed chroma before adding that center.
                let codes = [
                    (yy * 1023.0).round(),
                    ((p[2] - yy) / (2.0 * (1.0 - kb)) * 1023.0).round() + 512.0,
                    ((p[0] - yy) / (2.0 * (1.0 - kr)) * 1023.0).round() + 512.0,
                ];
                for (c, code) in codes.into_iter().enumerate() {
                    let plane = &mut frame.planes[c];
                    let offset = plane.cfg.yorigin * plane.cfg.stride
                        + plane.cfg.xorigin
                        + y * plane.cfg.stride
                        + x;
                    plane.data[offset] = code.clamp(0.0, 1023.0) as u16;
                }
            }
        }
    }
    let (payload, av1c) = match (context.as_mut(), frame) {
        (Some(context), Some(frame)) => {
            context
                .send_frame(Arc::new(frame))
                .context("sending HDR image to AV1 encoder")?;
            context.flush();
            let payload = loop {
                check_cancel(cancel)?;
                match context.receive_packet() {
                    Ok(packet) => break packet.data,
                    Err(EncoderStatus::Encoded) => continue,
                    Err(status) => bail!("HDR AV1 encoding failed: {status:?}"),
                }
            };
            (payload, context.container_sequence_header())
        }
        _ => (Vec::new(), Vec::new()),
    };
    Ok(ColorPass {
        payload,
        av1c,
        max_light,
        sum_light,
        clipped,
        staged: staged.map(|(_, r)| r),
        values: kept,
    })
}

/// The content light levels of a pass, as the `clli` box carries them.
pub(crate) fn light_levels(pass: &ColorPass, width: u32, height: u32) -> (u16, u16) {
    let max_content_light_nits = pass.max_light.ceil() as u16;
    let average_light_nits =
        (pass.sum_light / (f64::from(width) * f64::from(height))).ceil() as u16;
    (max_content_light_nits, average_light_nits)
}

/// The Exif item as `avif-serialize` is handed it (lane avif-exif,
/// `STREHL_AVIF_EXIF`). With `one_extent` (the default): the HEIF form,
/// already framed, a 4-byte big-endian offset of 0 to the TIFF header and
/// then the block. avif-serialize 0.8.9 keeps an item it recognises as
/// framed whole, in one `iloc` extent (`exif_extents` in its `lib.rs`), and
/// ffmpeg 8.1.1 can open the file. Without: the raw block, which the crate
/// frames itself as two extents (the 4 bytes, then the block), the bytes
/// of before; ffmpeg 8.1.1 refuses that ("iloc: extent_count > 1 is not
/// implemented"). The item's bytes are the same either way.
fn exif_item(block: Vec<u8>, one_extent: bool) -> Vec<u8> {
    if !one_extent {
        return block;
    }
    // `exif_block` always starts with a little-endian TIFF header, which is
    // what the crate looks for 4 bytes in.
    debug_assert!(block.starts_with(b"II*\0"));
    let mut item = Vec::with_capacity(4 + block.len());
    item.extend_from_slice(&0u32.to_be_bytes());
    item.extend_from_slice(&block);
    item
}

pub(crate) fn export_avif_job(
    path: &Path,
    job: &crate::export::Job<'_>,
) -> Result<(HdrExportReport, Option<StageReport>, Vec<String>)> {
    use crate::export::check_cancel;
    use avif_serialize::{Aviffy, constants as c};
    let (settings, recipe, image, cancel) = (job.settings, job.recipe, job.image, job.cancel);
    let [width, height] = job.layout.output;
    check_cancel(cancel)?;
    ensure!(
        !settings.hdr || image.origin == ImageOrigin::SceneLinear,
        "HDR export requires a scene-linear master; a clipped SDR photograph cannot recover HDR"
    );
    ensure!(
        width >= 16 && height >= 16,
        "AVIF encoding requires dimensions of at least 16 pixels"
    );
    let container_primaries = match settings.color_space {
        OutputColorSpace::Srgb => c::ColorPrimaries::Bt709,
        OutputColorSpace::DisplayP3 => c::ColorPrimaries::DisplayP3,
        OutputColorSpace::Rec2020 => c::ColorPrimaries::Bt2020,
    };
    let container_matrix = if settings.color_space == OutputColorSpace::Rec2020 {
        c::MatrixCoefficients::Bt2020Ncl
    } else {
        c::MatrixCoefficients::Bt709
    };
    let container_transfer = if settings.hdr {
        c::TransferCharacteristics::Smpte2084
    } else {
        c::TransferCharacteristics::Srgb
    };
    let pass = color_pass(job, true, false)?;
    let (max_content_light_nits, average_light_nits) = light_levels(&pass, width, height);
    check_cancel(cancel)?;
    let mut container = Aviffy::new();
    container
        .set_color_primaries(container_primaries)
        .set_transfer_characteristics(container_transfer)
        .set_matrix_coefficients(container_matrix)
        .set_full_color_range(true)
        .set_chroma_subsampling((false, false));
    if settings.hdr {
        container.set_content_light_level(max_content_light_nits, average_light_nits);
    }
    // Always: the Exif item carries the Strehl stamp (Software).
    container.set_exif(exif_item(
        crate::metadata::exif_block(&settings.metadata, job.extras.date_time.as_ref()),
        crate::finish_switches::avif_exif_one_extent(),
    ));
    let written = vec!["exif".to_owned()];
    let data = container.to_vec(&pass.payload, None, width, height, 10);
    crate::publish::new_file_checked(
        path,
        |file| {
            check_cancel(cancel)?;
            file.write_all(&data).context("writing completed AVIF")?;
            check_cancel(cancel)
        },
        || check_cancel(cancel),
    )?;
    let report = HdrExportReport {
        width,
        height,
        bit_depth: 10,
        color_primaries: settings.color_space.label().into(),
        transfer: if settings.hdr {
            "SMPTE ST 2084 (PQ)"
        } else {
            "sRGB (IEC 61966-2-1)"
        }
        .into(),
        reference_white_nits: recipe.hdr.reference_white_nits,
        peak_nits: recipe.hdr.peak_nits,
        max_content_light_nits,
        average_light_nits,
        clipped_samples: pass.clipped,
        bytes: data.len(),
    };
    Ok((report, pass.staged, written))
}

#[cfg(test)]
mod tests {
    use super::avif_tiles;

    #[test]
    fn tiles_follow_image_area_and_cap() {
        assert_eq!(avif_tiles(64, 40), 1);
        assert_eq!(avif_tiles(512, 512), 1);
        assert_eq!(avif_tiles(513, 512), 2);
        // The 2546-pixel web size: 2546 x 1698 is 16.5 tiles' worth.
        assert_eq!(avif_tiles(2546, 1698), 17);
        // A 60 MP four-shot master: 230, which rav1e rounds up to 16 x 16.
        assert_eq!(avif_tiles(9504, 6336), 230);
        assert_eq!(avif_tiles(16384, 16384), 256);
    }

    /// fix-finish-2026-12-09: an out-of-gamut Rec.2020 sample (blue under
    /// zero, as vibrance leaves a saturated green) keeps its luminance and
    /// the ratio of its in-range channels' distances from grey; the clamp
    /// it replaces raised the luminance and turned the hue. In range and at
    /// exactly zero it is the identity.
    #[test]
    fn the_hdr_gamut_blend_keeps_luminance_and_hue_direction() {
        use super::hdr_gamut;
        use crate::OutputColorSpace::Rec2020;
        let peak = 1000.0;
        let v = [120.0f32, 300.0, -40.0];
        let y = Rec2020.luminance(v);
        let b = hdr_gamut(v, peak, Rec2020);
        assert!(b.iter().all(|c| (0.0..=peak).contains(c)), "{b:?}");
        assert!(
            b[2].abs() < 1e-3,
            "the negative channel lands on zero: {b:?}"
        );
        assert!((Rec2020.luminance(b) - y).abs() < 1e-3 * y);
        // Along the line to grey: (c - y) shrinks by one factor.
        let k0 = (b[0] - y) / (v[0] - y);
        let k1 = (b[1] - y) / (v[1] - y);
        assert!((k0 - k1).abs() < 1e-4, "{k0} {k1}");
        let clamped = v.map(|c| c.clamp(0.0, peak));
        assert!(Rec2020.luminance(clamped) > y + 1.0);
        for v in [[0.0f32; 3], [10.0, 20.0, 30.0], [1000.0, 0.0, 500.0]] {
            assert_eq!(hdr_gamut(v, peak, Rec2020), v);
        }
        // Over the peak: blended toward grey, kept under it.
        let hot = hdr_gamut([1500.0, 400.0, 300.0], peak, Rec2020);
        assert!(hot.iter().all(|c| (0.0..=peak).contains(c)), "{hot:?}");
    }
}

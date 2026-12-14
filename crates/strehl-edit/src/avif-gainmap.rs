//! The gain-map AVIF export (lane d6-gainmap, `ExportSettings::gain_map`,
//! off by default): one file whose primary image is Strehl's SDR rendition,
//! coded exactly as the plain SDR AVIF export codes it, and whose ISO 21496-1
//! gain map brings back Strehl's HDR rendition on an HDR screen.
//!
//! Layout (AVIF 1.2.0, tone-map derived image item), written here rather
//! than by `avif-serialize`, which has no gain-map boxes:
//!
//! - item 1 `av01`: the SDR base, 10-bit 4:4:4, sRGB (nclx 1/13/1); primary.
//! - item 2 `tmap`: the derived HDR image; its payload is the ISO 21496-1
//!   metadata; nclx of the HDR export (PQ, `color_space`'s primaries) and `clli`.
//! - item 3 `av01`: the gain map, hidden, 10-bit 4:4:4, identity matrix
//!   (nclx 2/2/0), full size, one channel per colour.
//! - item 4 `Exif`: the Strehl stamp, as in every AVIF export.
//! - `dimg` 2 -> [1, 3], `cdsc` 4 -> [1], `altr` group [2, 1], brand `tmap`.
//!
//! The map. Per pixel and channel, in the HDR export's primaries and linear
//! light, `g = log2((hdr / 203 + d) / (sdr + d))`, with `sdr` the base's
//! value converted to those primaries and `d` a small regulariser used only
//! to compute `g`. (Computing it against the base as a decoder rebuilds it
//! from its 10-bit codes corrects the base's quantisation below 1 nit before
//! coding, but the coder loses most of that and the map grows up to 2.2
//! times: lane d6-gainmap, 2026-12-14, not done.)
//! The metadata's offsets are zero, so a viewer computes `sdr * 2^g`. Where a
//! channel of the HDR rendition is 0 (the owner's keyed ground), its gain is
//! the channel's lowest code, 24 stops down: whatever the base holds there
//! (a code or two of the coder's ringing beside the subject, or a sharpening
//! halo the HDR rendition does not have) decodes to black (the review of
//! 2026-12-14 measured a lift with libavif's 1/64 offsets; 8 stops left five
//! of the scarab's ground pixels near 0.02 nits). A channel with ground has
//! the map gamma 4 (ISO 21496-1 `gamma`): codes crowd towards "no change"
//! and the long way down to the ground costs few of them, so the step near
//! zero stays near 0.01 stop. Other channels have gamma 1. "No change" is an
//! exact code. 203 nits is the reference white a viewer gives the base's
//! white on a PQ display (BT.2408). The map is 10-bit.
use crate::{
    ExportSettings, OutputColorSpace,
    avif::{ColorPass, HdrExportReport, color_pass, encoder_config, light_levels},
    export::{Job, check_cancel},
    export_pipeline::StageReport,
    image::srgb_decode,
};
use anyhow::{Context as _, Result, bail, ensure};
use rav1e::prelude::*;
use serde::{Deserialize, Serialize};
use std::{io::Write, path::Path, sync::Arc};

/// The light a viewer gives the base's white on a PQ display (BT.2408).
pub(crate) const SDR_WHITE_NITS: f32 = 203.0;
/// Added to both sides of the ratio when the map is computed with zero
/// offsets (about one 10-bit code of the base near black); never written.
pub(crate) const REGULARISER: f32 = 1.0 / 16384.0;
/// The lowest gain a channel's content may have, in stops.
pub(crate) const MIN_GAIN_STOPS: f64 = -8.0;
/// The lowest gain any channel may have, in stops.
pub(crate) const FLOOR_GAIN_STOPS: f64 = -64.0;

/// How the map is made (lane d6-gainmap). The export uses
/// [`GainMapDesign::default`]; other designs are for experiments only.
#[doc(hidden)]
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct GainMapDesign {
    /// The base and alternate offsets of ISO 21496-1, in linear light where 1
    /// is SDR white; 0 for none. The map is `log2((hdr + k) / (sdr + k))` with
    /// `k` this offset (or [`REGULARISER`] when it is 0), so a viewer's
    /// `(sdr + k) 2^g - k` gives the HDR rendition back.
    pub offset: f32,
    /// The gain of a channel whose HDR rendition is 0 (the ground): the
    /// channel's lowest code, in stops.
    pub ground_gain: f64,
    /// The map gamma of a channel that has ground; other channels have 1.
    pub ground_gamma: u32,
}

impl Default for GainMapDesign {
    fn default() -> Self {
        Self {
            offset: 1.0 / 64.0,
            ground_gain: -6.0,
            ground_gamma: 1,
        }
    }
}
/// The map's bit depth and its highest code.
pub(crate) const MAP_BITS: usize = 10;
pub(crate) const LEVELS: f64 = 1023.0;
/// Denominator of every rational written (ISO 21496-1 stores fractions).
const DENOMINATOR: u32 = 1 << 24;

/// What the gain-map export wrote, beside the HDR report.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct GainMapReport {
    /// Bytes of the SDR base's and the gain map's AV1 payloads.
    pub base_bytes: usize,
    pub map_bytes: usize,
    /// log2 of the HDR side's peak over 203 nits.
    pub alternate_headroom: f64,
    /// Per channel (R, G, B of the HDR primaries), stops.
    pub gain_min: [f64; 3],
    pub gain_max: [f64; 3],
    /// The code that means "no change", per channel (of 1023).
    pub zero_code: [u16; 3],
}

/// ISO 21496-1 metadata as this writer uses it: three channels, one offset for
/// base and alternate, an integer gamma per channel, the map in the
/// alternate's colour space.
#[derive(Debug, Clone, PartialEq)]
pub(crate) struct GainMapMetadata {
    /// Numerators over [`DENOMINATOR`].
    pub min: [i32; 3],
    pub max: [i32; 3],
    /// Per channel; the stored map value is `((g - min) / (max - min))^gamma`.
    pub gamma: [u32; 3],
    /// Base and alternate offset, numerator over [`DENOMINATOR`].
    pub offset: i32,
    /// Numerator over [`DENOMINATOR`]; zero for an SDR base.
    pub base_headroom: u32,
    pub alternate_headroom: u32,
}

impl GainMapMetadata {
    pub fn min_stops(&self, c: usize) -> f64 {
        f64::from(self.min[c]) / f64::from(DENOMINATOR)
    }
    pub fn max_stops(&self, c: usize) -> f64 {
        f64::from(self.max[c]) / f64::from(DENOMINATOR)
    }
    /// The gain a code stands for, as a viewer computes it.
    #[cfg(test)]
    pub fn gain(&self, c: usize, code: u16) -> f64 {
        let (lo, hi) = (self.min_stops(c), self.max_stops(c));
        lo + (hi - lo) * (f64::from(code) / LEVELS).powf(1.0 / f64::from(self.gamma[c]))
    }

    /// The offset in linear light (1 = SDR white).
    #[cfg(test)]
    pub fn offset_linear(&self) -> f64 {
        f64::from(self.offset) / f64::from(DENOMINATOR)
    }

    /// The nearest code to a gain.
    pub fn code(&self, c: usize, g: f64) -> u16 {
        let (lo, hi) = (self.min_stops(c), self.max_stops(c));
        let u = ((g - lo) / (hi - lo)).clamp(0.0, 1.0);
        (u.powf(f64::from(self.gamma[c])) * LEVELS)
            .round()
            .clamp(0.0, LEVELS) as u16
    }

    /// The `tmap` item's payload: `version` 0, then GainMapMetadata (ISO
    /// 21496-1 clause C.2.2; field order as libavif 1.4.2 writes it).
    pub fn payload(&self) -> Vec<u8> {
        let mut p = Vec::with_capacity(6 + 16 + 3 * 40);
        p.push(0); // version
        p.extend_from_slice(&0u16.to_be_bytes()); // minimum_version
        p.extend_from_slice(&0u16.to_be_bytes()); // writer_version
        p.push(0b1000_0000); // is_multichannel 1, use_base_colour_space 0
        let base = if self.base_headroom == 0 {
            (0, 1)
        } else {
            (self.base_headroom, DENOMINATOR)
        };
        for (n, d) in [base, (self.alternate_headroom, DENOMINATOR)] {
            p.extend_from_slice(&n.to_be_bytes());
            p.extend_from_slice(&d.to_be_bytes());
        }
        for c in 0..3 {
            p.extend_from_slice(&self.min[c].to_be_bytes());
            p.extend_from_slice(&DENOMINATOR.to_be_bytes());
            p.extend_from_slice(&self.max[c].to_be_bytes());
            p.extend_from_slice(&DENOMINATOR.to_be_bytes());
            p.extend_from_slice(&self.gamma[c].to_be_bytes()); // gamma
            p.extend_from_slice(&1u32.to_be_bytes());
            let offset = if self.offset == 0 {
                (0, 1)
            } else {
                (self.offset, DENOMINATOR)
            };
            for (n, d) in [offset, offset] {
                // base offset, then alternate offset
                p.extend_from_slice(&n.to_be_bytes());
                p.extend_from_slice(&d.to_be_bytes());
            }
        }
        p
    }
}

/// A computed gain map: codes row-major RGB, and its metadata.
pub(crate) struct GainMap {
    pub codes: Vec<u16>,
    pub meta: GainMapMetadata,
    pub zero_code: [u16; 3],
}

/// The base's coded SDR value of one channel to linear light (0..1).
#[inline]
fn base_linear(p: [f32; 3]) -> [f32; 3] {
    p.map(|v| srgb_decode(v.clamp(0.0, 1.0)))
}

/// Range of one channel with "no change" (0 stops) an exact code, for a map
/// gamma: returns the numerators of min and max over [`DENOMINATOR`] and the
/// zero code. `lo` may reach [`FLOOR_GAIN_STOPS`].
pub(crate) fn channel_range(lo: f64, hi: f64, gamma: u32) -> (i32, i32, u16) {
    let gamma = f64::from(gamma.max(1));
    let lo = lo.clamp(FLOOR_GAIN_STOPS, 0.0);
    let hi = hi
        .max(0.0)
        .min(f64::from(i32::MAX) / f64::from(DENOMINATOR) / 2.0);
    if hi - lo < 1e-6 {
        // A flat channel: one code step of 1/1023 stop, zero at code 0.
        return (0, (f64::from(DENOMINATOR) / 1.0).round() as i32, 0);
    }
    // The zero code k, then the range that puts zero exactly on it.
    let u0 = -lo / (hi - lo);
    let k = (u0.powf(gamma) * LEVELS).round().clamp(0.0, LEVELS);
    let uk = (k / LEVELS).powf(1.0 / gamma);
    let below = if uk > 0.0 { -lo / uk } else { 0.0 };
    let above = if uk < 1.0 { hi / (1.0 - uk) } else { 0.0 };
    let range = below.max(above);
    let d = f64::from(DENOMINATOR);
    (
        (-uk * range * d).floor() as i32,
        ((1.0 - uk) * range * d).ceil() as i32,
        k as u16,
    )
}

/// The gain map from the two renditions at the output size: `sdr` the base's
/// sRGB-coded values, `hdr` the HDR export's light in nits in `alt`'s
/// primaries; both row-major RGB.
pub(crate) fn compute_map(
    sdr: &[f32],
    hdr: &[f32],
    alt: OutputColorSpace,
    peak: f32,
    design: GainMapDesign,
) -> GainMap {
    assert_eq!(sdr.len(), hdr.len());
    let n = sdr.len() / 3;
    // The offset as written (a rational), so the map is computed with it.
    let offset = (f64::from(design.offset.max(0.0)) * f64::from(DENOMINATOR)).round() as i32;
    let k = if offset > 0 {
        (f64::from(offset) / f64::from(DENOMINATOR)) as f32
    } else {
        REGULARISER
    };
    // NaN marks a ground channel: it takes the channel's lowest code.
    let gains: Vec<f32> = (0..n)
        .flat_map(|i| {
            let s = alt.convert_from_linear_srgb(base_linear([
                sdr[3 * i],
                sdr[3 * i + 1],
                sdr[3 * i + 2],
            ]));
            let h = [hdr[3 * i], hdr[3 * i + 1], hdr[3 * i + 2]].map(|v| v / SDR_WHITE_NITS);
            [0, 1, 2].map(|c| {
                if h[c] <= 0.0 {
                    f32::NAN
                } else {
                    ((h[c] + k) / (s[c].max(0.0) + k))
                        .log2()
                        .max(MIN_GAIN_STOPS as f32)
                }
            })
        })
        .collect();
    let mut lo = [0.0f64; 3];
    let mut hi = [0.0f64; 3];
    let mut ground = [false; 3];
    for (i, g) in gains.iter().enumerate() {
        let c = i % 3;
        if g.is_nan() {
            ground[c] = true;
        } else {
            lo[c] = lo[c].min(f64::from(*g));
            hi[c] = hi[c].max(f64::from(*g));
        }
    }
    let mut min = [0i32; 3];
    let mut max = [0i32; 3];
    let mut zero_code = [0u16; 3];
    let mut gamma = [1u32; 3];
    for c in 0..3 {
        if ground[c] {
            lo[c] = lo[c].min(design.ground_gain.max(FLOOR_GAIN_STOPS));
            gamma[c] = design.ground_gamma.max(1);
        }
        let (a, b, z) = channel_range(lo[c], hi[c], gamma[c]);
        min[c] = a;
        max[c] = b;
        zero_code[c] = z;
    }
    let headroom = (f64::from(peak.max(SDR_WHITE_NITS)) / f64::from(SDR_WHITE_NITS))
        .log2()
        .max(1.0 / 256.0);
    let meta = GainMapMetadata {
        min,
        max,
        gamma,
        offset,
        base_headroom: 0,
        alternate_headroom: (headroom * f64::from(DENOMINATOR)).round() as u32,
    };
    let codes = gains
        .iter()
        .enumerate()
        .map(|(i, g)| {
            if g.is_nan() {
                0
            } else {
                meta.code(i % 3, f64::from(*g))
            }
        })
        .collect();
    GainMap {
        codes,
        meta,
        zero_code,
    }
}

/// The HDR side as a viewer computes it at full headroom, in nits, from the
/// base's coded values and a map's codes: `((sdr + k) 2^g - k) 203`, with a
/// negative result shown as 0.
#[cfg(test)]
pub(crate) fn apply_map(
    sdr: [f32; 3],
    codes: [u16; 3],
    meta: &GainMapMetadata,
    alt: OutputColorSpace,
) -> [f64; 3] {
    let s = alt.convert_from_linear_srgb(base_linear(sdr));
    let k = meta.offset_linear();
    [0, 1, 2].map(|c| {
        ((f64::from(s[c]) + k) * meta.gain(c, codes[c]).exp2() - k).max(0.0)
            * f64::from(SDR_WHITE_NITS)
    })
}

/// Codes an RGB image with rav1e at the export's speed, quality and tiles:
/// 4:4:4, full range, identity matrix (Y holds G, U B, V R), so the three
/// channels stay apart. Returns the payload and its `av1C` record.
pub(crate) fn encode_rgb<T: Pixel>(
    settings: &ExportSettings,
    (width, height, bit_depth): (u32, u32, usize),
    (primaries, transfer): (ColorPrimaries, TransferCharacteristics),
    codes: &[T],
    cancel: &std::sync::atomic::AtomicBool,
) -> Result<(Vec<u8>, Vec<u8>)> {
    let mut config = encoder_config(settings, width, height);
    config.bit_depth = bit_depth;
    config.color_description = Some(ColorDescription {
        color_primaries: primaries,
        transfer_characteristics: transfer,
        matrix_coefficients: MatrixCoefficients::Identity,
    });
    let threads = std::thread::available_parallelism().map_or(1, usize::from);
    let mut context: Context<T> = Config::new()
        .with_encoder_config(config)
        .with_threads(threads)
        .new_context()
        .context("configuring the gain map's AV1 encoder")?;
    let mut frame = context.new_frame();
    let (w, h) = (width as usize, height as usize);
    ensure!(codes.len() == w * h * 3, "gain map size mismatch");
    // AV1's identity matrix carries G, B, R in the Y, U, V planes.
    for (plane_index, channel) in [(0usize, 1usize), (1, 2), (2, 0)] {
        let plane = &mut frame.planes[plane_index];
        let (stride, xo, yo) = (plane.cfg.stride, plane.cfg.xorigin, plane.cfg.yorigin);
        for y in 0..h {
            let row = &mut plane.data[(yo + y) * stride + xo..(yo + y) * stride + xo + w];
            for (x, out) in row.iter_mut().enumerate() {
                *out = codes[(y * w + x) * 3 + channel];
            }
        }
    }
    context
        .send_frame(Arc::new(frame))
        .context("sending the gain map to the AV1 encoder")?;
    context.flush();
    let payload = loop {
        check_cancel(cancel)?;
        match context.receive_packet() {
            Ok(packet) => break packet.data,
            Err(EncoderStatus::Encoded) => continue,
            Err(status) => bail!("gain map AV1 encoding failed: {status:?}"),
        }
    };
    Ok((payload, context.container_sequence_header()))
}

/// nclx triple of an output space: (primaries, matrix).
fn nclx_primaries_matrix(space: OutputColorSpace) -> (u16, u16) {
    match space {
        OutputColorSpace::Srgb => (1, 1),
        OutputColorSpace::DisplayP3 => (12, 1),
        OutputColorSpace::Rec2020 => (9, 9),
    }
}

/// Everything the container holds.
pub(crate) struct GainMapFile<'a> {
    pub width: u32,
    pub height: u32,
    pub base_av1: &'a [u8],
    pub base_av1c: &'a [u8],
    /// (primaries, transfer, matrix) of the base.
    pub base_nclx: (u16, u16, u16),
    pub base_depth: u8,
    pub map_av1: &'a [u8],
    pub map_av1c: &'a [u8],
    pub map_depth: u8,
    pub tmap: &'a [u8],
    pub alt_nclx: (u16, u16, u16),
    pub alt_depth: u8,
    pub clli: Option<(u16, u16)>,
    pub exif: Option<&'a [u8]>,
}

fn bx(typ: &[u8; 4], body: &[u8]) -> Vec<u8> {
    let mut b = Vec::with_capacity(body.len() + 8);
    b.extend_from_slice(
        &u32::try_from(body.len() + 8)
            .unwrap_or(u32::MAX)
            .to_be_bytes(),
    );
    b.extend_from_slice(typ);
    b.extend_from_slice(body);
    b
}

fn full(typ: &[u8; 4], version: u8, flags: u32, body: &[u8]) -> Vec<u8> {
    let mut b = Vec::with_capacity(body.len() + 4);
    b.push(version);
    b.extend_from_slice(&flags.to_be_bytes()[1..]);
    b.extend_from_slice(body);
    bx(typ, &b)
}

fn nclx(t: (u16, u16, u16)) -> Vec<u8> {
    let mut b = b"nclx".to_vec();
    for v in [t.0, t.1, t.2] {
        b.extend_from_slice(&v.to_be_bytes());
    }
    b.push(0x80); // full range
    bx(b"colr", &b)
}

fn pixi(depth: u8) -> Vec<u8> {
    full(b"pixi", 0, 0, &[3, depth, depth, depth])
}

/// The whole file. Item data sits in one `mdat` in item order.
pub(crate) fn write_file(f: &GainMapFile<'_>) -> Result<Vec<u8>> {
    let ftyp = {
        let mut b = b"avif".to_vec();
        b.extend_from_slice(&0u32.to_be_bytes());
        for brand in [b"avif", b"mif1", b"miaf", b"tmap"] {
            b.extend_from_slice(brand);
        }
        bx(b"ftyp", &b)
    };
    // (item id, data) in mdat order
    let mut data: Vec<(u16, Vec<u8>)> = vec![
        (1, f.base_av1.to_vec()),
        (2, f.tmap.to_vec()),
        (3, f.map_av1.to_vec()),
    ];
    if let Some(exif) = f.exif {
        // HEIF Exif item: a 4-byte offset to the TIFF header, then the block.
        let mut e = 0u32.to_be_bytes().to_vec();
        e.extend_from_slice(exif);
        data.push((4, e));
    }
    let total: usize = data.iter().map(|(_, d)| d.len()).sum();
    ensure!(
        total < (u32::MAX as usize) / 2,
        "gain-map AVIF larger than this writer supports"
    );
    let meta = |mdat_body_start: u32| -> Vec<u8> {
        let hdlr = full(b"hdlr", 0, 0, &{
            let mut b = vec![0u8; 4];
            b.extend_from_slice(b"pict");
            b.extend_from_slice(&[0u8; 12]);
            b.push(0);
            b
        });
        let pitm = full(b"pitm", 0, 0, &1u16.to_be_bytes());
        let iloc = {
            let mut b = vec![0x44, 0x00]; // offset_size 4, length_size 4, base_offset_size 0
            b.extend_from_slice(&(data.len() as u16).to_be_bytes());
            let mut offset = mdat_body_start;
            for (id, d) in &data {
                b.extend_from_slice(&id.to_be_bytes());
                b.extend_from_slice(&0u16.to_be_bytes()); // data_reference_index
                b.extend_from_slice(&1u16.to_be_bytes()); // one extent
                b.extend_from_slice(&offset.to_be_bytes());
                b.extend_from_slice(&(d.len() as u32).to_be_bytes());
                offset += d.len() as u32;
            }
            full(b"iloc", 0, 0, &b)
        };
        let iinf = {
            let infe = |id: u16, hidden: bool, typ: &[u8; 4], name: &str| {
                let mut b = id.to_be_bytes().to_vec();
                b.extend_from_slice(&0u16.to_be_bytes());
                b.extend_from_slice(typ);
                b.extend_from_slice(name.as_bytes());
                b.push(0);
                full(b"infe", 2, u32::from(hidden), &b)
            };
            let mut b = (data.len() as u16).to_be_bytes().to_vec();
            b.extend(infe(1, false, b"av01", "Color"));
            b.extend(infe(2, false, b"tmap", "GMap"));
            b.extend(infe(3, true, b"av01", "GMap"));
            if f.exif.is_some() {
                b.extend(infe(4, false, b"Exif", "Exif"));
            }
            full(b"iinf", 0, 0, &b)
        };
        let iref = {
            let single = |typ: &[u8; 4], from: u16, to: &[u16]| {
                let mut b = from.to_be_bytes().to_vec();
                b.extend_from_slice(&(to.len() as u16).to_be_bytes());
                for t in to {
                    b.extend_from_slice(&t.to_be_bytes());
                }
                bx(typ, &b)
            };
            let mut b = single(b"dimg", 2, &[1, 3]);
            if f.exif.is_some() {
                b.extend(single(b"cdsc", 4, &[1]));
            }
            full(b"iref", 0, 0, &b)
        };
        let iprp = {
            let ispe = {
                let mut b = f.width.to_be_bytes().to_vec();
                b.extend_from_slice(&f.height.to_be_bytes());
                full(b"ispe", 0, 0, &b)
            };
            // property indices, from 1
            let mut props: Vec<Vec<u8>> = vec![
                ispe,                     // 1
                pixi(f.base_depth),       // 2
                bx(b"av1C", f.base_av1c), // 3
                nclx(f.base_nclx),        // 4
                nclx(f.alt_nclx),         // 5
                pixi(f.map_depth),        // 6
                bx(b"av1C", f.map_av1c),  // 7
                nclx((2, 2, 0)),          // 8
                pixi(f.alt_depth),        // 9
            ];
            let mut tmap_props: Vec<u8> = vec![1, 9, 5];
            if let Some((cll, fall)) = f.clli {
                let mut b = cll.to_be_bytes().to_vec();
                b.extend_from_slice(&fall.to_be_bytes());
                props.push(bx(b"clli", &b)); // 10
                tmap_props.push(10);
            }
            let ipco = bx(b"ipco", &props.concat());
            // essential bit on av1C
            let assoc: [(u16, Vec<u8>); 3] = [
                (1, vec![1, 2, 0x80 | 3, 4]),
                (2, tmap_props),
                (3, vec![1, 6, 0x80 | 7, 8]),
            ];
            let mut b = (assoc.len() as u32).to_be_bytes().to_vec();
            for (id, a) in &assoc {
                b.extend_from_slice(&id.to_be_bytes());
                b.push(a.len() as u8);
                b.extend_from_slice(a);
            }
            let ipma = full(b"ipma", 0, 0, &b);
            bx(b"iprp", &[ipco, ipma].concat())
        };
        let grpl = {
            let mut b = 5u32.to_be_bytes().to_vec(); // group id, distinct from item ids
            b.extend_from_slice(&2u32.to_be_bytes());
            b.extend_from_slice(&2u32.to_be_bytes());
            b.extend_from_slice(&1u32.to_be_bytes());
            bx(b"grpl", &full(b"altr", 0, 0, &b))
        };
        full(
            b"meta",
            0,
            0,
            &[hdlr, pitm, iloc, iinf, iref, iprp, grpl].concat(),
        )
    };
    let probe = meta(0);
    let mdat_body_start = u32::try_from(ftyp.len() + probe.len() + 8)?;
    let meta = meta(mdat_body_start);
    ensure!(
        meta.len() == probe.len(),
        "gain-map AVIF layout changed size"
    );
    let mdat = bx(
        b"mdat",
        &data.into_iter().flat_map(|(_, d)| d).collect::<Vec<u8>>(),
    );
    Ok([ftyp, meta, mdat].concat())
}

/// The two renditions of a gain-map export at the output size: the SDR base
/// as the plain SDR AVIF export develops it (sRGB, `sdr_knee`; coded when
/// `encode_base`), and the HDR export's light in `color_space` (not coded).
/// Both keep their values.
pub(crate) fn renditions(
    job: &Job<'_>,
    sdr_knee: crate::GamutKnee,
    encode_base: bool,
) -> Result<(ColorPass, ColorPass)> {
    // The base: the plain SDR AVIF export's settings, so its coding is the same.
    let sdr_settings = ExportSettings {
        hdr: false,
        gain_map: false,
        color_space: OutputColorSpace::Srgb,
        ..job.settings.clone()
    };
    let sdr_job = Job {
        image: job.image,
        recipe: job.recipe,
        settings: &sdr_settings,
        extras: job.extras,
        layout: job.layout,
        stages: job.stages,
        knee: sdr_knee,
        cancel: job.cancel,
    };
    let base = color_pass(&sdr_job, encode_base, true)?;
    let hdr_settings = ExportSettings {
        hdr: true,
        gain_map: false,
        ..job.settings.clone()
    };
    let hdr_job = Job {
        settings: &hdr_settings,
        ..sdr_job
    };
    let hdr = color_pass(&hdr_job, false, true)?;
    Ok((base, hdr))
}

/// The gain-map export: the SDR base exactly as the plain SDR AVIF export
/// codes it (sRGB, `sdr_knee`), the HDR export's light in `color_space`, the
/// map between them, and the container. `job.settings` has `hdr` and
/// `gain_map` set.
pub(crate) fn export_gainmap_avif_job(
    path: &Path,
    job: &Job<'_>,
    sdr_knee: crate::GamutKnee,
    design: GainMapDesign,
) -> Result<(
    HdrExportReport,
    Option<StageReport>,
    Vec<String>,
    GainMapReport,
)> {
    let (settings, recipe, cancel) = (job.settings, job.recipe, job.cancel);
    let [width, height] = job.layout.output;
    check_cancel(cancel)?;
    ensure!(
        settings.gain_map && settings.hdr,
        "a gain-map export is an HDR export"
    );
    ensure!(
        job.image.origin == crate::ImageOrigin::SceneLinear,
        "HDR export requires a scene-linear master; a clipped SDR photograph cannot recover HDR"
    );
    ensure!(
        width >= 16 && height >= 16,
        "AVIF encoding requires dimensions of at least 16 pixels"
    );
    let (base, hdr) = renditions(job, sdr_knee, true)?;
    check_cancel(cancel)?;
    let (sdr_values, hdr_values) = match (&base.values, &hdr.values) {
        (Some(s), Some(h)) => (s, h),
        _ => bail!("gain-map export lost a rendition"),
    };
    let map = compute_map(
        sdr_values,
        hdr_values,
        settings.color_space,
        hdr.max_light,
        design,
    );
    let (map_av1, map_av1c) = encode_rgb(
        settings,
        (width, height, MAP_BITS),
        (
            ColorPrimaries::Unspecified,
            TransferCharacteristics::Unspecified,
        ),
        &map.codes,
        cancel,
    )?;
    let (max_cll, max_fall) = light_levels(&hdr, width, height);
    let (cp, mc) = nclx_primaries_matrix(settings.color_space);
    let tmap = map.meta.payload();
    let exif = crate::metadata::exif_block(&settings.metadata, job.extras.date_time.as_ref());
    let file = write_file(&GainMapFile {
        width,
        height,
        base_av1: &base.payload,
        base_av1c: &base.av1c,
        base_nclx: (1, 13, 1),
        base_depth: 10,
        map_av1: &map_av1,
        map_av1c: &map_av1c,
        map_depth: MAP_BITS as u8,
        tmap: &tmap,
        alt_nclx: (cp, 16, mc),
        alt_depth: 10,
        clli: Some((max_cll, max_fall)),
        exif: Some(&exif),
    })?;
    crate::publish::new_file_checked(
        path,
        |out| {
            check_cancel(cancel)?;
            out.write_all(&file)
                .context("writing completed gain-map AVIF")?;
            check_cancel(cancel)
        },
        || check_cancel(cancel),
    )?;
    let report = HdrExportReport {
        width,
        height,
        bit_depth: 10,
        color_primaries: settings.color_space.label().into(),
        transfer: "SMPTE ST 2084 (PQ), via an ISO 21496-1 gain map on an sRGB base".into(),
        reference_white_nits: recipe.hdr.reference_white_nits,
        peak_nits: recipe.hdr.peak_nits,
        max_content_light_nits: max_cll,
        average_light_nits: max_fall,
        clipped_samples: hdr.clipped,
        bytes: file.len(),
    };
    let gain = GainMapReport {
        base_bytes: base.payload.len(),
        map_bytes: map_av1.len(),
        alternate_headroom: f64::from(map.meta.alternate_headroom) / f64::from(DENOMINATOR),
        gain_min: [0, 1, 2].map(|c| map.meta.min_stops(c)),
        gain_max: [0, 1, 2].map(|c| map.meta.max_stops(c)),
        zero_code: map.zero_code,
    };
    Ok((report, base.staged, vec!["exif".to_owned()], gain))
}

#[cfg(test)]
#[path = "avif-gainmap-tests.rs"]
mod tests;

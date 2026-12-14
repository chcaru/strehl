//! Tests of the gain-map AVIF export (lane d6-gainmap). The independent
//! decoder round trip (libavif's `avifgainmaputil`) and the browser check
//! are in experiments/frontier-impl-2026-12-10/d6-gainmap/scripts.
use super::*;
use crate::{
    DevelopmentRecipe, DisplayBaseline, ExportFormat, ImageOrigin, LinearImage, export_image,
};
use std::sync::atomic::AtomicBool;

fn be16(b: &[u8], o: usize) -> u16 {
    u16::from_be_bytes([b[o], b[o + 1]])
}
fn be32(b: &[u8], o: usize) -> u32 {
    u32::from_be_bytes([b[o], b[o + 1], b[o + 2], b[o + 3]])
}

/// Top-level or child boxes: (type, body start, end).
fn boxes(b: &[u8], mut off: usize, end: usize) -> Vec<([u8; 4], usize, usize)> {
    let mut out = Vec::new();
    while off + 8 <= end {
        let size = be32(b, off) as usize;
        assert!(size >= 8 && off + size <= end, "bad box at {off}");
        out.push((
            [b[off + 4], b[off + 5], b[off + 6], b[off + 7]],
            off + 8,
            off + size,
        ));
        off += size;
    }
    out
}

fn child(b: &[u8], start: usize, end: usize, typ: &[u8; 4]) -> (usize, usize) {
    boxes(b, start, end)
        .into_iter()
        .find(|(t, _, _)| t == typ)
        .map(|(_, s, e)| (s, e))
        .unwrap_or_else(|| panic!("no {}", String::from_utf8_lossy(typ)))
}

/// Item id -> its bytes, by the file's own iloc (version 0, 4-byte fields).
fn items(b: &[u8]) -> std::collections::BTreeMap<u16, Vec<u8>> {
    let (ms, me) = child(b, 0, b.len(), b"meta");
    let (ls, _) = child(b, ms + 4, me, b"iloc");
    assert_eq!(b[ls], 0, "iloc version");
    assert_eq!(b[ls + 4], 0x44);
    let n = be16(b, ls + 6) as usize;
    let mut p = ls + 8;
    let mut out = std::collections::BTreeMap::new();
    for _ in 0..n {
        let id = be16(b, p);
        assert_eq!(be16(b, p + 4), 1, "one extent");
        let (o, l) = (be32(b, p + 6) as usize, be32(b, p + 10) as usize);
        out.insert(id, b[o..o + l].to_vec());
        p += 14;
    }
    out
}

fn scene(width: u32, height: u32) -> LinearImage {
    // A black ground with a lit subject in the middle and a few glints far
    // above white; placed like the owner's masters (a baseline with a shoulder).
    let (w, h) = (width as usize, height as usize);
    let mut pixels = vec![0.0f32; w * h * 3];
    for y in h / 4..3 * h / 4 {
        for x in w / 4..3 * w / 4 {
            let i = (y * w + x) * 3;
            let t = (x as f32 * 0.37).sin().abs() * (y as f32 * 0.21).cos().abs();
            pixels[i] = 0.05 + 0.5 * t;
            pixels[i + 1] = 0.08 + 0.4 * t;
            pixels[i + 2] = 0.02 + 0.2 * t;
            if (x + 3 * y) % 11 == 0 {
                pixels[i] = 6.0;
                pixels[i + 1] = 5.5;
                pixels[i + 2] = 3.0;
            }
        }
    }
    LinearImage {
        width,
        height,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(DisplayBaseline {
            black: 0.0,
            white: 1.0,
            contrast: 0.3,
            exposure_gain: 1.0,
            shoulder: Some(0.8),
        }),
        baked_recipe: None,
    }
}

fn settings(gain_map: bool, hdr: bool, color_space: OutputColorSpace) -> ExportSettings {
    ExportSettings {
        format: ExportFormat::Avif,
        color_space,
        hdr,
        quality: 90,
        speed: 10,
        gain_map,
        ..Default::default()
    }
}

fn export(dir: &Path, name: &str, image: &LinearImage, s: &ExportSettings) -> Vec<u8> {
    let path = dir.join(name);
    export_image(
        &path,
        image,
        &DevelopmentRecipe::default(),
        s,
        &AtomicBool::new(false),
    )
    .unwrap();
    std::fs::read(path).unwrap()
}

#[test]
fn no_change_is_an_exact_code_and_the_range_is_covered() {
    for gamma in [1, GROUND_GAMMA] {
        for (lo, hi) in [
            (-1.73, 2.48),
            (-0.1, 0.33),
            (0.0, 2.3),
            (-3.0, 0.0),
            (-24.0, 2.3),
            (-24.0, 0.13),
            (0.0, 0.0),
        ] {
            let (a, b, k) = channel_range(lo, hi, gamma);
            let meta = GainMapMetadata {
                min: [a; 3],
                max: [b; 3],
                gamma: [gamma; 3],
                base_headroom: 0,
                alternate_headroom: 1,
            };
            assert!(
                meta.gain(0, k).abs() < 1e-6,
                "{lo}..{hi} gamma {gamma}: zero code {k} is {}",
                meta.gain(0, k)
            );
            assert_eq!(meta.code(0, 0.0), k);
            assert!(meta.min_stops(0) <= lo + 1e-9 && meta.max_stops(0) >= hi - 1e-9);
            assert!(i64::from(b) - i64::from(a) > 0);
            // Near "no change" a code step stays small (the reason for gamma 4
            // on a channel that reaches the ground's 24 stops).
            if (gamma == GROUND_GAMMA || hi - lo < 10.0) && k > 0 && k < 1023 {
                let step = meta.gain(0, k + 1) - meta.gain(0, k);
                assert!(step < 0.02, "{lo}..{hi} gamma {gamma}: step {step}");
            }
        }
    }
}

#[test]
fn black_stays_black_whatever_the_map_code() {
    // The owner's ground: base black, HDR black. With zero offsets every map
    // code, including codes a lossy coder could produce, decodes to zero.
    let sdr = vec![0.0f32; 3 * 4];
    let hdr = vec![0.0f32; 3 * 4];
    let map = compute_map(&sdr, &hdr, OutputColorSpace::Rec2020, 1000.0);
    // The ground's gain is the lowest code: 24 stops down, with gamma 4.
    assert!(map.codes.iter().all(|c| *c == 0));
    assert!((map.meta.gain(0, 0) - GROUND_GAIN_STOPS).abs() < 1e-4);
    assert_eq!(map.meta.gamma, [GROUND_GAMMA; 3]);
    for code in 0..=1023u16 {
        let out = apply_map([0.0; 3], [code; 3], &map.meta, OutputColorSpace::Rec2020);
        assert_eq!(out, [0.0; 3], "code {code}");
    }
    // The control: a non-zero offset (libavif's 1/64) lifts black by a code error.
    let lifted = (0.0 + 1.0 / 64.0) * (map.meta.gain(0, map.zero_code[0] + 1)).exp2() - 1.0 / 64.0;
    assert!(lifted > 0.0);
}

#[test]
fn the_map_gives_back_the_hdr_rendition() {
    // Pairs of (sRGB-coded SDR, HDR nits in Rec.2020): body pixels alike,
    // shadows a little brighter in HDR, glints far above white.
    let space = OutputColorSpace::Rec2020;
    let mut sdr = Vec::new();
    let mut hdr = Vec::new();
    for i in 0..200 {
        let p = [
            0.01 + 0.004 * i as f32,
            0.02 + 0.0045 * i as f32,
            0.015 + 0.003 * i as f32,
        ]
        .map(|v| v.min(1.0));
        let lin = space.convert_from_linear_srgb(base_linear(p));
        let boost = if i > 180 {
            4.5
        } else if i < 20 {
            1.08
        } else {
            1.0
        };
        sdr.extend_from_slice(&p);
        hdr.extend(lin.map(|v| v * SDR_WHITE_NITS * boost));
    }
    let map = compute_map(&sdr, &hdr, space, 1000.0);
    for i in 0..200 {
        let s = [sdr[3 * i], sdr[3 * i + 1], sdr[3 * i + 2]];
        let codes = [map.codes[3 * i], map.codes[3 * i + 1], map.codes[3 * i + 2]];
        let out = apply_map(s, codes, &map.meta, space);
        for c in 0..3 {
            let want = f64::from(hdr[3 * i + c]);
            let code = codes[c];
            let step = (map.meta.gain(c, code.saturating_add(1).min(1023))
                - map.meta.gain(c, code.saturating_sub(1)))
                / 2.0;
            // half a code step of gain, plus the regulariser's pull near black
            let tol = want * ((step / 2.0).exp2() - 1.0) + f64::from(REGULARISER) * 203.0 * 4.0;
            assert!(
                (out[c] - want).abs() <= tol,
                "pixel {i} channel {c}: {} against {want}",
                out[c]
            );
        }
    }
    let headroom = f64::from(map.meta.alternate_headroom) / f64::from(1u32 << 24);
    assert!((headroom - (1000.0f64 / 203.0).log2()).abs() < 1e-6);
}

#[test]
fn the_tmap_payload_is_iso_21496_1_with_three_channels_and_zero_offsets() {
    let meta = GainMapMetadata {
        min: [-5, -6, -7],
        max: [100, 200, 300],
        gamma: [1, 4, 1],
        base_headroom: 0,
        alternate_headroom: 3 << 23,
    };
    let p = meta.payload();
    // the same length libavif 1.4.2 writes for three channels
    assert_eq!(p.len(), 142);
    assert_eq!(&p[..6], &[0, 0, 0, 0, 0, 0b1000_0000]);
    assert_eq!(be32(&p, 6), 0);
    assert_eq!(be32(&p, 10), 1);
    assert_eq!(be32(&p, 14), 3 << 23);
    assert_eq!(be32(&p, 18), 1 << 24);
    // channel 1: min -6 / 2^24, max 200 / 2^24, gamma 4/1, offsets 0/1
    let c = 22 + 40;
    assert_eq!(be32(&p, c) as i32, -6);
    assert_eq!(be32(&p, c + 8) as i32, 200);
    assert_eq!((be32(&p, c + 16), be32(&p, c + 20)), (4, 1));
    assert_eq!((be32(&p, c + 24), be32(&p, c + 28)), (0, 1));
    assert_eq!((be32(&p, c + 32), be32(&p, c + 36)), (0, 1));
}

#[test]
fn the_file_has_the_items_references_and_group_of_avif_1_2() {
    let dir = tempfile::tempdir().unwrap();
    let image = scene(48, 32);
    let b = export(
        dir.path(),
        "gm.avif",
        &image,
        &settings(true, true, OutputColorSpace::Rec2020),
    );
    let top = boxes(&b, 0, b.len());
    assert_eq!(
        top.iter().map(|t| t.0).collect::<Vec<_>>(),
        [*b"ftyp", *b"meta", *b"mdat"]
    );
    let (fs, fe) = (top[0].1, top[0].2);
    assert_eq!(&b[fs..fs + 4], b"avif");
    assert!(b[fs + 8..fe].chunks(4).any(|c| c == b"tmap"));
    let (ms, me) = (top[1].1, top[1].2);
    let (ps, _) = child(&b, ms + 4, me, b"pitm");
    assert_eq!(be16(&b, ps + 4), 1);
    let (is, ie) = child(&b, ms + 4, me, b"iinf");
    let infe: Vec<(u16, u32, [u8; 4])> = boxes(&b, is + 6, ie)
        .into_iter()
        .map(|(_, s, _)| {
            (
                be16(&b, s + 4),
                be32(&b, s) & 0xff_ffff,
                [b[s + 8], b[s + 9], b[s + 10], b[s + 11]],
            )
        })
        .collect();
    assert_eq!(
        infe,
        [
            (1, 0, *b"av01"),
            (2, 0, *b"tmap"),
            (3, 1, *b"av01"),
            (4, 0, *b"Exif")
        ]
    );
    let (rs, re) = child(&b, ms + 4, me, b"iref");
    let refs = boxes(&b, rs + 4, re);
    assert_eq!(&refs[0].0, b"dimg");
    let d = refs[0].1;
    assert_eq!(
        (
            be16(&b, d),
            be16(&b, d + 2),
            be16(&b, d + 4),
            be16(&b, d + 6)
        ),
        (2, 2, 1, 3)
    );
    let (gs, ge) = child(&b, ms + 4, me, b"grpl");
    let (as_, _) = child(&b, gs, ge, b"altr");
    assert_eq!(
        (be32(&b, as_ + 8), be32(&b, as_ + 12), be32(&b, as_ + 16)),
        (2, 2, 1)
    );
    let it = items(&b);
    assert_eq!(it[&2].len(), 142);
    assert_eq!(&it[&4][..4], &[0, 0, 0, 0]);
}

#[test]
fn the_base_is_the_plain_sdr_avif_exports_coding() {
    // The primary image's AV1 bytes equal those of the plain SDR AVIF export
    // (sRGB, same quality and speed): pixel for pixel what it decodes to.
    let dir = tempfile::tempdir().unwrap();
    let image = scene(64, 40);
    for space in [OutputColorSpace::Rec2020, OutputColorSpace::DisplayP3] {
        let gm = export(
            dir.path(),
            &format!("gm-{space:?}.avif"),
            &image,
            &settings(true, true, space),
        );
        let sdr = export(
            dir.path(),
            &format!("sdr-{space:?}.avif"),
            &image,
            &settings(false, false, OutputColorSpace::Srgb),
        );
        let base = &items(&gm)[&1];
        let (_, ms, me) = boxes(&sdr, 0, sdr.len())[2];
        let plain = &sdr[ms..me];
        assert!(
            plain.windows(base.len()).any(|w| w == base.as_slice()),
            "the base's AV1 payload is not the SDR export's"
        );
    }
}

#[test]
fn the_ground_of_an_export_stays_black_on_the_hdr_side() {
    // Decode the written map and the base's values as the writer saw them:
    // where the HDR rendition is black, the HDR side is exactly black.
    let image = scene(64, 40);
    let (w, h) = (64usize, 40usize);
    let space = OutputColorSpace::Rec2020;
    // The renditions straight from development, as the export computes them.
    let recipe = DevelopmentRecipe::default();
    let prepared = recipe.prepare();
    let knee = crate::GamutKnee::for_picture(&image, OutputColorSpace::Srgb);
    let mut sdr = Vec::new();
    let mut hdr = Vec::new();
    for i in 0..w * h {
        let raw = [
            image.pixels[3 * i],
            image.pixels[3 * i + 1],
            image.pixels[3 * i + 2],
        ];
        let uv = [0.0, 0.0];
        sdr.extend(crate::export_pipeline::sdr_value(
            &image,
            &prepared,
            OutputColorSpace::Srgb,
            &knee,
            raw,
            uv,
        ));
        hdr.extend(
            space
                .convert_from_linear_srgb(image.developed_sample(raw, uv, &prepared))
                .map(|v| (v * recipe.hdr.reference_white_nits).clamp(0.0, recipe.hdr.peak_nits)),
        );
    }
    let map = compute_map(&sdr, &hdr, space, 1000.0);
    let mut ground = 0;
    for i in 0..w * h {
        if hdr[3 * i..3 * i + 3].iter().all(|v| *v == 0.0) {
            ground += 1;
            let s = [sdr[3 * i], sdr[3 * i + 1], sdr[3 * i + 2]];
            assert_eq!(
                s, [0.0; 3],
                "the SDR base is black where the HDR rendition is"
            );
            for err in [-3i32, 0, 3] {
                let codes = [0, 1, 2]
                    .map(|c| (i32::from(map.codes[3 * i + c]) + err).clamp(0, 1023) as u16);
                assert_eq!(apply_map(s, codes, &map.meta, space), [0.0; 3]);
                // The base's coder may leave a few codes of ringing on the
                // ground beside the subject: the ground's gain darkens it
                // below today's HDR file's ground (0.00043 nits, MEASURED).
                let ringing = [3.0 / 1023.0; 3];
                let out = apply_map(ringing, codes, &map.meta, space);
                assert!(
                    out.iter().all(|v| *v < 0.0005),
                    "ringing decodes to {out:?} nits"
                );
            }
        }
    }
    assert!(
        ground > w * h / 3,
        "the scene has a ground ({ground} pixels)"
    );
}

#[test]
fn a_gain_map_is_refused_outside_hdr_avif_and_on_a_display_master() {
    let dir = tempfile::tempdir().unwrap();
    for (format, hdr) in [
        (ExportFormat::Jpeg, false),
        (ExportFormat::Avif, false),
        (ExportFormat::Tiff, false),
    ] {
        let s = ExportSettings {
            format,
            ..settings(true, hdr, OutputColorSpace::Rec2020)
        };
        assert!(s.validate().is_err(), "{format:?} hdr {hdr}");
    }
    let mut display = scene(32, 32);
    display.origin = ImageOrigin::DisplayReferred;
    display.baseline = None;
    display
        .pixels
        .iter_mut()
        .for_each(|v| *v = v.clamp(0.0, 1.0));
    let path = dir.path().join("refused.avif");
    let err = export_image(
        &path,
        &display,
        &DevelopmentRecipe::default(),
        &settings(true, true, OutputColorSpace::Rec2020),
        &AtomicBool::new(false),
    );
    assert!(err.is_err());
    assert!(!path.exists(), "no file is left by a refused export");
    // Too small to code: refused before any file.
    let tiny = scene(8, 8);
    let path = dir.path().join("tiny.avif");
    assert!(
        export_image(
            &path,
            &tiny,
            &DevelopmentRecipe::default(),
            &settings(true, true, OutputColorSpace::Rec2020),
            &AtomicBool::new(false)
        )
        .is_err()
    );
    assert!(!path.exists());
}

#[test]
fn the_gain_map_setting_is_omitted_when_off() {
    let s = ExportSettings::default();
    let json = serde_json::to_value(&s).unwrap();
    assert!(json.get("gain_map").is_none());
    let on = ExportSettings {
        gain_map: true,
        ..s
    };
    assert_eq!(serde_json::to_value(&on).unwrap()["gain_map"], true);
}

/// Writes a fixture with Strehl's container whose base and alternate
/// disagree (the review's test, roles turned): the base is HDR (PQ, Rec.2020,
/// horizontal bars, 1000 and 20 nits, base headroom 2.3), the alternate SDR
/// (vertical bars, headroom 0). On an SDR screen a viewer that reads and
/// applies Strehl's map shows vertical bars; one that ignores it, horizontal.
/// Run by the experiment: `STREHL_GAINMAP_FIXTURE=<path> cargo test ... --
/// --ignored write_swapped_fixture`.
#[test]
#[ignore]
fn write_swapped_fixture() {
    let Ok(path) = std::env::var("STREHL_GAINMAP_FIXTURE") else {
        return;
    };
    let (w, h) = (512usize, 256usize);
    let pq = |nits: f32| crate::avif::pq_encode(nits);
    let mut base_codes = Vec::with_capacity(w * h * 3);
    let mut gains = Vec::with_capacity(w * h * 3);
    for y in 0..h {
        for x in 0..w {
            let nits = if (y / 32) % 2 == 0 { 1000.0 } else { 20.0 };
            let alt = if (x / 32) % 2 == 0 { 0.8f32 } else { 0.05 };
            let code = (pq(nits) * 1023.0).round() as u16;
            let base_lin = nits / SDR_WHITE_NITS;
            // ISO 21496-1 stores log2(HDR / SDR) whichever is the base; with
            // the base the HDR side, a viewer applies it with weight -1.
            let g = ((base_lin + REGULARISER) / (alt + REGULARISER)).log2();
            for _ in 0..3 {
                base_codes.push(code);
                gains.push(g);
            }
        }
    }
    let lo = gains.iter().copied().fold(f32::INFINITY, f32::min);
    let hi = gains.iter().copied().fold(f32::NEG_INFINITY, f32::max);
    // The map's depth: 10 as the export writes it; 8 when
    // STREHL_GAINMAP_FIXTURE_BITS=8 (a control of the viewer's 10-bit path).
    // The map gamma: 1, or STREHL_GAINMAP_FIXTURE_GAMMA (10-bit only), so a
    // viewer's handling of the gamma the ground uses can be seen.
    let bits: usize = std::env::var("STREHL_GAINMAP_FIXTURE_BITS")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(MAP_BITS);
    let gamma: u32 = std::env::var("STREHL_GAINMAP_FIXTURE_GAMMA")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(1);
    assert!(bits == MAP_BITS || gamma == 1);
    let (a, b, _) = channel_range(f64::from(lo), f64::from(hi), gamma);
    let headroom = (1000.0f64 / 203.0).log2();
    let meta = GainMapMetadata {
        min: [a; 3],
        max: [b; 3],
        gamma: [gamma; 3],
        base_headroom: (headroom * f64::from(DENOMINATOR)).round() as u32,
        alternate_headroom: 0,
    };
    let levels = f64::from((1u32 << bits) - 1);
    let codes: Vec<u16> = gains
        .iter()
        .map(|g| {
            if bits == MAP_BITS {
                meta.code(0, f64::from(*g))
            } else {
                ((f64::from(*g) - meta.min_stops(0)) / (meta.max_stops(0) - meta.min_stops(0))
                    * levels)
                    .round()
                    .clamp(0.0, levels) as u16
            }
        })
        .collect();
    let s = settings(true, true, OutputColorSpace::Rec2020);
    let cancel = AtomicBool::new(false);
    let (base_av1, base_av1c) = encode_rgb(
        &s,
        (w as u32, h as u32, 10),
        (ColorPrimaries::BT2020, TransferCharacteristics::SMPTE2084),
        &base_codes,
        &cancel,
    )
    .unwrap();
    let unspecified = (
        ColorPrimaries::Unspecified,
        TransferCharacteristics::Unspecified,
    );
    let (map_av1, map_av1c) = if bits == 8 {
        let codes8: Vec<u8> = codes.iter().map(|c| *c as u8).collect();
        encode_rgb(&s, (w as u32, h as u32, 8), unspecified, &codes8, &cancel)
    } else {
        encode_rgb(&s, (w as u32, h as u32, bits), unspecified, &codes, &cancel)
    }
    .unwrap();
    let tmap = meta.payload();
    let file = write_file(&GainMapFile {
        width: w as u32,
        height: h as u32,
        base_av1: &base_av1,
        base_av1c: &base_av1c,
        base_nclx: (9, 16, 0),
        base_depth: 10,
        map_av1: &map_av1,
        map_av1c: &map_av1c,
        map_depth: bits as u8,
        tmap: &tmap,
        alt_nclx: (1, 13, 1),
        alt_depth: 8,
        clli: None,
        exif: None,
    })
    .unwrap();
    std::fs::write(path, file).unwrap();
}

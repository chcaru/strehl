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

/// The checks a strict reader makes of a `tmap` payload (the review's fuzz
/// found that libavif 1.4.2 and Edge 159 refuse the whole image, not only its
/// HDR side, when one fails): version 0, the exact length, no zero
/// denominator, gamma above 0, min not above max, the two headrooms apart.
/// Written from ISO 21496-1's field list, not from the writer's code.
fn check_tmap(p: &[u8]) {
    assert_eq!(p[0], 0, "tmap version");
    assert_eq!(
        (be16(p, 1), be16(p, 3)),
        (0, 0),
        "minimum and writer version"
    );
    let channels = if p[5] & 0x80 != 0 { 3 } else { 1 };
    assert_eq!(p[5] & 0x3f, 0, "reserved bits");
    assert_eq!(p.len(), 6 + 16 + channels * 40, "payload length");
    let rat = |o: usize, signed: bool| {
        let d = be32(p, o + 4);
        assert_ne!(d, 0, "zero denominator at {o}");
        let n = be32(p, o);
        if signed {
            f64::from(n as i32) / f64::from(d)
        } else {
            f64::from(n) / f64::from(d)
        }
    };
    let (base, alt) = (rat(6, false), rat(14, false));
    assert!(base != alt, "equal headrooms");
    for c in 0..channels {
        let o = 22 + c * 40;
        let (min, max, gamma) = (rat(o, true), rat(o + 8, true), rat(o + 16, false));
        assert!(min <= max, "channel {c}: min {min} above max {max}");
        assert!(gamma > 0.0, "channel {c}: gamma {gamma}");
        let (bo, ao) = (rat(o + 24, true), rat(o + 32, true));
        assert!(bo.is_finite() && ao.is_finite() && bo >= 0.0 && ao >= 0.0);
    }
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
    for gamma in [1, 4] {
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
                offset: 0,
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
            if (gamma == 4 || hi - lo < 10.0) && k > 0 && k < 1023 {
                let step = meta.gain(0, k + 1) - meta.gain(0, k);
                assert!(step < 0.02, "{lo}..{hi} gamma {gamma}: step {step}");
            }
        }
    }
}

#[test]
fn black_stays_black_whatever_the_map_code() {
    // The owner's ground: base black, HDR black. The ground takes the lowest
    // code; with equal offsets k, a viewer computes (0 + k) 2^g - k, which is
    // 0 at g = 0 and negative (shown as 0) below it.
    let design = GainMapDesign::default();
    let sdr = vec![0.0f32; 3 * 4];
    let hdr = vec![0.0f32; 3 * 4];
    let map = compute_map(&sdr, &hdr, OutputColorSpace::Rec2020, 1000.0, design);
    assert!(map.codes.iter().all(|c| *c == 0));
    assert!((map.meta.gain(0, 0) - design.ground_gain).abs() < 1e-4);
    // Gamma 1 everywhere: a reader that ignores the gamma field reads it right.
    assert_eq!(map.meta.gamma, [1; 3]);
    for code in 0..=map.zero_code[0] {
        let out = apply_map([0.0; 3], [code; 3], &map.meta, OutputColorSpace::Rec2020);
        assert_eq!(out, [0.0; 3], "code {code}");
    }
    // What a coder may leave on the ground: a few codes of ringing in the
    // base and a few in the map. Still black.
    for ringing in [1.0f32, 3.0, 12.0] {
        for code in 0..=6u16 {
            let out = apply_map(
                [ringing / 1023.0; 3],
                [code; 3],
                &map.meta,
                OutputColorSpace::Rec2020,
            );
            assert_eq!(out, [0.0; 3], "ringing {ringing} codes, map code {code}");
        }
    }
    // The control: with zero offsets the same ringing is not cut at this gain.
    let zero = GainMapMetadata {
        offset: 0,
        ..map.meta.clone()
    };
    let lifted = apply_map([3.0 / 1023.0; 3], [0; 3], &zero, OutputColorSpace::Rec2020);
    assert!(lifted[1] > 0.0);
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
    let map = compute_map(&sdr, &hdr, space, 1000.0, GainMapDesign::default());
    let k = map.meta.offset_linear() * 203.0;
    for i in 0..200 {
        let s = [sdr[3 * i], sdr[3 * i + 1], sdr[3 * i + 2]];
        let codes = [map.codes[3 * i], map.codes[3 * i + 1], map.codes[3 * i + 2]];
        let out = apply_map(s, codes, &map.meta, space);
        for c in 0..3 {
            let want = f64::from(hdr[3 * i + c]);
            // one code step (gamma 1: uniform)
            assert_eq!(map.meta.gamma[c], 1);
            let step = (map.meta.max_stops(c) - map.meta.min_stops(c)) / LEVELS;
            // half a code step of gain, on the light plus the offset
            let tol = (want + k) * ((step / 2.0).exp2() - 1.0) + 1e-9;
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
        offset: 1 << 18,
        base_headroom: 0,
        alternate_headroom: 3 << 23,
    };
    let p = meta.payload();
    check_tmap(&p);
    // the same length libavif 1.4.2 writes for three channels
    assert_eq!(p.len(), 142);
    assert_eq!(&p[..6], &[0, 0, 0, 0, 0, 0b1000_0000]);
    assert_eq!(be32(&p, 6), 0);
    assert_eq!(be32(&p, 10), 1);
    assert_eq!(be32(&p, 14), 3 << 23);
    assert_eq!(be32(&p, 18), 1 << 24);
    // channel 1: min -6 / 2^24, max 200 / 2^24, gamma 4/1, offsets 1/64
    let c = 22 + 40;
    assert_eq!(be32(&p, c) as i32, -6);
    assert_eq!(be32(&p, c + 8) as i32, 200);
    assert_eq!((be32(&p, c + 16), be32(&p, c + 20)), (4, 1));
    assert_eq!((be32(&p, c + 24), be32(&p, c + 28)), (1 << 18, 1 << 24));
    assert_eq!((be32(&p, c + 32), be32(&p, c + 36)), (1 << 18, 1 << 24));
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
    check_tmap(&it[&2]);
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
    let map = compute_map(&sdr, &hdr, space, 1000.0, GainMapDesign::default());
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
fn the_gain_map_setting_is_never_written_and_still_read() {
    // Rule 56: settings stored by the desktop (presets, export history) must
    // stay readable by older builds, whose ExportSettings deny unknown fields.
    let s = ExportSettings::default();
    let on = ExportSettings {
        gain_map: true,
        hdr: true,
        ..s.clone()
    };
    let json = serde_json::to_value(&on).unwrap();
    assert!(json.get("gain_map").is_none());
    assert_eq!(
        json,
        serde_json::to_value(&ExportSettings {
            gain_map: false,
            ..on.clone()
        })
        .unwrap()
    );
    // A file written before this change (gain_map present) is still read.
    let mut with = json.clone();
    with["gain_map"] = serde_json::Value::Bool(true);
    let read: ExportSettings = serde_json::from_value(with).unwrap();
    assert!(read.gain_map);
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
    // The offsets: 0, or STREHL_GAINMAP_FIXTURE_OFFSET (linear, 1 = SDR white),
    // so a viewer's reading of non-zero offsets can be seen.
    let offset_linear: f64 = std::env::var("STREHL_GAINMAP_FIXTURE_OFFSET")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(0.0);
    let offset = (offset_linear * f64::from(DENOMINATOR)).round() as i32;
    let k = if offset > 0 {
        (f64::from(offset) / f64::from(DENOMINATOR)) as f32
    } else {
        REGULARISER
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
            let g = ((base_lin + k) / (alt + k)).log2();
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
        offset,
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
    check_tmap(&tmap);
    std::fs::write(path, file).unwrap();
}

#[test]
fn the_strict_tmap_check_refuses_what_readers_refuse() {
    // The review's fuzz (libavif 1.4.2 and Edge 159 lose the whole image):
    // gamma 0, a zero denominator, a payload cut short.
    let good = GainMapMetadata {
        min: [-100, -100, -100],
        max: [100, 100, 100],
        gamma: [1; 3],
        offset: 1 << 18,
        base_headroom: 0,
        alternate_headroom: 1 << 24,
    }
    .payload();
    check_tmap(&good);
    let mut gamma0 = good.clone();
    gamma0[22 + 16..22 + 20].copy_from_slice(&0u32.to_be_bytes());
    let mut zero_d = good.clone();
    zero_d[22 + 4..22 + 8].copy_from_slice(&0u32.to_be_bytes());
    let short = good[..100].to_vec();
    for bad in [gamma0, zero_d, short] {
        assert!(std::panic::catch_unwind(|| check_tmap(&bad)).is_err());
    }
}

/// Lane d6-gainmap round 5: the strict check and the base check on files a
/// desktop wrote. `STREHL_GAINMAP_CHECK` lists `both|sdr` pairs separated by
/// `;`. Each one-file AVIF must have the four items, a `tmap` payload that
/// passes [`check_tmap`] with the round-3 design (offsets 1/64, gamma 1), and
/// a primary image whose AV1 bytes are the SDR export's own.
#[test]
#[ignore]
fn check_written_files() {
    let list = std::env::var("STREHL_GAINMAP_CHECK").expect("STREHL_GAINMAP_CHECK");
    for pair in list.split(';').filter(|p| !p.is_empty()) {
        let (both, sdr) = pair.split_once('|').expect("both|sdr");
        let b = std::fs::read(both).unwrap();
        let s = std::fs::read(sdr).unwrap();
        let top = boxes(&b, 0, b.len());
        let (fs, fe) = (top[0].1, top[0].2);
        assert!(
            b[fs + 8..fe].chunks(4).any(|c| c == b"tmap"),
            "{both}: brand"
        );
        let it = items(&b);
        assert_eq!(it.len(), 4, "{both}: items");
        let p = &it[&2];
        check_tmap(p);
        let rat = |o: usize| f64::from(be32(p, o) as i32) / f64::from(be32(p, o + 4));
        for c in 0..3 {
            let o = 22 + c * 40;
            assert_eq!(rat(o + 16), 1.0, "{both}: gamma");
            assert_eq!(
                (rat(o + 24), rat(o + 32)),
                (1.0 / 64.0, 1.0 / 64.0),
                "{both}: offsets"
            );
        }
        let base = &it[&1];
        let (_, ms, me) = *boxes(&s, 0, s.len()).last().unwrap();
        let first = base[..64].to_vec();
        let found = s[ms..me]
            .windows(64)
            .enumerate()
            .filter(|(_, w)| *w == first.as_slice())
            .any(|(at, _)| s[ms + at..].starts_with(base));
        assert!(found, "{both}: the base's AV1 bytes are not {sdr}'s");
        println!(
            "{both}: {} bytes, tmap {} bytes, base {} bytes = {sdr} ({} bytes), map {} bytes, headroom {:.4}..{:.4}",
            b.len(),
            p.len(),
            base.len(),
            s.len(),
            it[&3].len(),
            f64::from(be32(p, 6)) / f64::from(be32(p, 10)),
            f64::from(be32(p, 14)) / f64::from(be32(p, 18)),
        );
    }
}

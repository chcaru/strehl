//! Byte freeze for exports and recipe files that use no P7 option.
//! The hashes were recorded by this file at commit 61effa01b, before the P7
//! export split. Failure witness: any change to development, encoding or
//! serialization of an option-free export makes a hash differ.
//!
//! Since h-develop (2026-11-22) every PNG, JPEG and AVIF also names Strehl
//! (`metadata.rs`). The stamp is purely additive, and this file proves it:
//! the stamp's chunks (PNG) and segments (JPEG) are removed, and an AVIF is
//! rebuilt from its own AV1 payload and colour properties without the Exif
//! item, and the result must still hash to the 61effa01b bytes. TIFFs carried
//! their stamp (Software) already and are compared whole.
mod common;

use sha2::{Digest, Sha256};
use std::sync::atomic::AtomicBool;
use strehl_edit::*;

/// The file as it was before the stamp, after checking that the stamp is
/// there and says Strehl.
fn unstamped(name: &str, bytes: &[u8]) -> Vec<u8> {
    if name.contains("-Tiff") || name == "coverage-Tiff" {
        return bytes.to_vec();
    }
    if name.contains("-Png") || name == "coverage-Png" {
        let mut out = bytes[..8].to_vec();
        let (mut software, mut xmp) = (false, false);
        let mut at = 8;
        while at < bytes.len() {
            let n = u32::from_be_bytes(bytes[at..at + 4].try_into().unwrap()) as usize;
            let chunk = &bytes[at..at + 12 + n];
            let (kind, data) = (&chunk[4..8], &chunk[8..8 + n]);
            if kind == b"tEXt" && data == b"Software\0Strehl" {
                software = true;
            } else if kind == b"iTXt" && data.starts_with(b"XML:com.adobe.xmp\0") {
                let text = std::str::from_utf8(&data[22..]).unwrap();
                assert!(text.contains("<xmp:CreatorTool>Strehl</xmp:CreatorTool>"));
                xmp = true;
            } else {
                out.extend_from_slice(chunk);
            }
            at += 12 + n;
        }
        assert!(software && xmp, "{name} is not stamped");
        return out;
    }
    if name.contains("-Jpeg") {
        let mut out = bytes[..2].to_vec();
        let (mut exif, mut xmp) = (false, false);
        let mut at = 2;
        loop {
            let marker = bytes[at + 1];
            let n = u16::from_be_bytes([bytes[at + 2], bytes[at + 3]]) as usize;
            let segment = &bytes[at..at + 2 + n];
            let payload = &segment[4..];
            if marker == 0xe1 && payload.starts_with(b"Exif\0\0") {
                assert_eq!(
                    common::ifd_ascii(&payload[6..]),
                    vec![(305, "Strehl".into())]
                );
                exif = true;
            } else if marker == 0xe1 && payload.starts_with(b"http://ns.adobe.com/xap/1.0/\0") {
                let text = std::str::from_utf8(&payload[29..]).unwrap();
                assert!(text.contains("<xmp:CreatorTool>Strehl</xmp:CreatorTool>"));
                xmp = true;
            } else {
                out.extend_from_slice(segment);
            }
            at += 2 + n;
            if marker == 0xda {
                out.extend_from_slice(&bytes[at..]);
                break;
            }
        }
        assert!(exif && xmp, "{name} is not stamped");
        return out;
    }
    assert!(name.contains("-Avif"), "{name}");
    let avif = common::read_avif(bytes);
    assert_eq!(
        common::ifd_ascii(avif.exif_tiff().expect("an Exif item")),
        vec![(305, "Strehl".into())],
        "{name}"
    );
    use avif_serialize::{Aviffy, constants as c};
    let hdr = name.ends_with("-true");
    let (primaries, matrix) = if name.contains("-Rec2020-") {
        (c::ColorPrimaries::Bt2020, c::MatrixCoefficients::Bt2020Ncl)
    } else if name.contains("-DisplayP3-") {
        (c::ColorPrimaries::DisplayP3, c::MatrixCoefficients::Bt709)
    } else {
        (c::ColorPrimaries::Bt709, c::MatrixCoefficients::Bt709)
    };
    let transfer = if hdr {
        c::TransferCharacteristics::Smpte2084
    } else {
        c::TransferCharacteristics::Srgb
    };
    let colr = avif.colr.expect("colour properties");
    assert_eq!(
        colr,
        (primaries as u16, transfer as u16, matrix as u16, true),
        "{name}"
    );
    let mut container = Aviffy::new();
    container
        .set_color_primaries(primaries)
        .set_transfer_characteristics(transfer)
        .set_matrix_coefficients(matrix)
        .set_full_color_range(true)
        .set_chroma_subsampling((false, false));
    if hdr {
        let (max, average) = avif.clli.expect("an HDR file states its light level");
        container.set_content_light_level(max, average);
    }
    let payload = avif.item(b"av01").expect("the image item");
    container.to_vec(payload, None, avif.size[0], avif.size[1], 10)
}

fn hex(bytes: &[u8]) -> String {
    Sha256::digest(bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect()
}

fn scene() -> LinearImage {
    LinearImage {
        width: 64,
        height: 40,
        pixels: (0..64 * 40)
            .flat_map(|i| {
                let (x, y) = ((i % 64) as f32, (i / 64) as f32);
                let r = 0.002 + 0.03 * x + 0.4 * ((x * 0.7).sin() * (y * 0.3).cos()).abs();
                let g = 0.01 + 0.02 * y + 0.2 * ((x + y) * 0.21).sin().abs();
                let b = -0.01 + 0.05 * ((x * y) % 7.0);
                [r, g, b]
            })
            .collect(),
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn placed() -> LinearImage {
    LinearImage {
        baseline: Some(DisplayBaseline {
            black: 0.004,
            white: 1.4,
            contrast: 0.55,
            exposure_gain: 1.3,
            shoulder: None,
        }),
        ..scene()
    }
}

fn display() -> LinearImage {
    let mut image = scene();
    image.origin = ImageOrigin::DisplayReferred;
    image.pixels.iter_mut().for_each(|v| *v = v.clamp(0.0, 1.0));
    image
}

fn region(id: &str, shape: RegionShape, exposure: f32, enabled: bool) -> RegionAdjustment {
    RegionAdjustment {
        id: id.into(),
        name: format!("Region {id}"),
        note: String::new(),
        shape,
        feather: 0.4,
        enabled,
        adjustments: Adjustments {
            exposure,
            saturation: 20.0,
            temperature: -15.0,
            ..Default::default()
        },
        source_range: None,
    }
}

fn edited() -> DevelopmentRecipe {
    DevelopmentRecipe {
        global: Adjustments {
            exposure: 0.4,
            contrast: 18.0,
            highlights: -30.0,
            shadows: 25.0,
            whites: 5.0,
            blacks: -8.0,
            vibrance: 12.0,
            saturation: 6.0,
            temperature: 9.0,
            tint: -4.0,
        },
        regions: vec![
            region(
                "e",
                RegionShape::Ellipse {
                    center: [0.3, 0.4],
                    radius: [0.2, 0.3],
                },
                0.8,
                true,
            ),
            region(
                "r",
                RegionShape::Rectangle {
                    min: [0.55, 0.1],
                    max: [0.95, 0.6],
                },
                -0.7,
                true,
            ),
            region(
                "p",
                RegionShape::Polygon {
                    points: vec![[0.1, 0.9], [0.5, 0.55], [0.8, 0.95]],
                },
                1.2,
                true,
            ),
            region(
                "off",
                RegionShape::Ellipse {
                    center: [0.5, 0.5],
                    radius: [0.5, 0.5],
                },
                3.0,
                false,
            ),
        ],
        ..Default::default()
    }
}

fn settings(format: ExportFormat, color_space: OutputColorSpace, hdr: bool) -> ExportSettings {
    let mut settings: ExportSettings = serde_json::from_value(serde_json::json!({
        "format": format,
        "color_space": color_space,
        "hdr": hdr,
        "quality": 90,
        "speed": 10,
    }))
    .unwrap();
    // Before P7 every TIFF carried the recipe; the freeze pins that behaviour.
    if format == ExportFormat::Tiff {
        settings = with_recipe_switch(settings);
    }
    settings
}

/// The pre-P7 TIFF always carried the recipe; P7 made it a switch (off).
fn with_recipe_switch(mut settings: ExportSettings) -> ExportSettings {
    settings.embed_recipe = true;
    settings
}

fn cases() -> Vec<(String, Vec<u8>)> {
    let dir = tempfile::tempdir().unwrap();
    let mut out = Vec::new();
    let images = [
        ("scene", scene()),
        ("placed", placed()),
        ("display", display()),
    ];
    let recipes = [
        ("neutral", DevelopmentRecipe::default()),
        ("edited", edited()),
    ];
    let spaces = [
        OutputColorSpace::Srgb,
        OutputColorSpace::DisplayP3,
        OutputColorSpace::Rec2020,
    ];
    for (image_name, image) in &images {
        for (recipe_name, recipe) in &recipes {
            for space in spaces {
                let mut formats = vec![
                    (ExportFormat::Tiff, false),
                    (ExportFormat::Png, false),
                    (ExportFormat::Jpeg, false),
                    (ExportFormat::Avif, false),
                ];
                if image.origin == ImageOrigin::SceneLinear {
                    formats.push((ExportFormat::Avif, true));
                }
                for (format, hdr) in formats {
                    let name = format!("{image_name}-{recipe_name}-{space:?}-{format:?}-{hdr}");
                    let path = dir.path().join(&name);
                    export_image(
                        &path,
                        image,
                        recipe,
                        &settings(format, space, hdr),
                        &AtomicBool::new(false),
                    )
                    .unwrap();
                    out.push((name, std::fs::read(&path).unwrap()));
                }
            }
        }
    }
    let mask: Vec<u8> = (0..64 * 40)
        .map(|i| {
            if (i % 64) < 50 && (i / 64) > 3 {
                255
            } else {
                0
            }
        })
        .collect();
    for format in [ExportFormat::Tiff, ExportFormat::Png] {
        let name = format!("coverage-{format:?}");
        let path = dir.path().join(&name);
        export_image_with_coverage(
            &path,
            &scene(),
            &edited(),
            &settings(format, OutputColorSpace::Srgb, false),
            &AtomicBool::new(false),
            Some(&mask),
        )
        .unwrap();
        out.push((name, std::fs::read(&path).unwrap()));
    }
    out
}

/// Recorded at 61effa01b. AVIF fixtures are one 64x64 superblock, so the
/// encoder's tile count (thread-dependent) cannot change them.
///
/// Changed deliberately by the specular-subject plan's GT3 (2026-12-05),
/// recorded again for those cases only: every SDR Display P3 and Rec.2020
/// export (developed in their own primaries instead of converted from the
/// sRGB view, so colour outside sRGB survives; of the neutral
/// display-referred fixture only the 16-bit TIFF and PNG changed, as
/// rounding of the skipped sRGB round trip would), and the placed
/// fixtures' sRGB exports (the gamut knee replaces the clip for their
/// out-of-gamut samples). Scene and display-referred sRGB exports are
/// unchanged.
///
/// Changed deliberately again on 2026-12-09 by the HDR gamut blend
/// (`STREHL_HDR_GAMUT`, on by default; experiments/fixes-2026-12-09):
/// the twelve HDR AVIF cases only, recorded again under `cargo test`
/// (debug). With `STREHL_HDR_GAMUT=off` all of them reproduce their
/// previous bytes; no SDR case moved.
const FROZEN: &[(&str, &str)] = &[
    (
        "scene-neutral-Srgb-Tiff-false",
        "4f671781ee8e81396aa37ea28d259a47aabc7e0535509c0c1623fee1a709a72d",
    ),
    (
        "scene-neutral-Srgb-Png-false",
        "68ec909874f1e9252e512c284e9b240f67ea0f503185072a10fd2ce2212e9015",
    ),
    (
        "scene-neutral-Srgb-Jpeg-false",
        "8362c0b0c65e2a8a53ac6ea633052be17ce2dd497c533f395178d4e6b14d740a",
    ),
    (
        "scene-neutral-Srgb-Avif-false",
        "a42813fb215da8c81fce5eb73e30e25728d30ce419c28517179363ed66d31ca4",
    ),
    (
        "scene-neutral-Srgb-Avif-true",
        "ef504d9d81201c03d3b7cbdeaddefb7570b835a66ebfbde37a9956f3564325db",
    ),
    (
        "scene-neutral-DisplayP3-Tiff-false",
        "8cf5c51002ae3939de438b2b669661f224eaefed1ef7fd59d7a1c1f98622f392",
    ),
    (
        "scene-neutral-DisplayP3-Png-false",
        "a45983100568308b8fc8bab085f809a9cbe97224774b42a28c68b4489d2f1504",
    ),
    (
        "scene-neutral-DisplayP3-Jpeg-false",
        "d9160c9a9a53955ed6bd944c0df7f6a409d5c5893e490e4e22b406fd56b49e2b",
    ),
    (
        "scene-neutral-DisplayP3-Avif-false",
        "dd7bde552c8b0db9dfad3a9bbf75e027ddce4f6eceec0173403cad739cf3205f",
    ),
    (
        "scene-neutral-DisplayP3-Avif-true",
        "f812a7abb055dfaf22176c49a1007c5626dfb66dccf347e13a2f00e05dcbadb0",
    ),
    (
        "scene-neutral-Rec2020-Tiff-false",
        "166abfb332880b1eeab418ab338703db38beec62b375e4ea7d905e80ad3ad94f",
    ),
    (
        "scene-neutral-Rec2020-Png-false",
        "4fbace35c0fa59bb4999b857bef76ece95d7978d6598b3ceb324f360fccb4eac",
    ),
    (
        "scene-neutral-Rec2020-Jpeg-false",
        "5d2588f3983c058a806edfedcaa6f18924cd6f19cb232fe15776b7443eb400b5",
    ),
    (
        "scene-neutral-Rec2020-Avif-false",
        "0badc43b22cbc3a97da65c723ff102a5197a3a3a5e5f062d66dd6b629776113c",
    ),
    (
        "scene-neutral-Rec2020-Avif-true",
        "371a55cee702ab9f50c4478b0f5e9af9588b9812b083cee8fe1dce8866602bd2",
    ),
    (
        "scene-edited-Srgb-Tiff-false",
        "f374a02276fc18bb6ec65ae3d2ebad1f9c0214df93a766e4ecd4f90292e5292d",
    ),
    (
        "scene-edited-Srgb-Png-false",
        "d073770e3c5d218c941c43dc39cb976f50638ca987f74448f2afc76192c11c4b",
    ),
    (
        "scene-edited-Srgb-Jpeg-false",
        "2d3812a95b500e955b0290dc4e0f2ad2374f1bd36abc58a1c11a99ec9cc00595",
    ),
    (
        "scene-edited-Srgb-Avif-false",
        "2ac29d02649bea4b7a8caca0e09d41216fcb58b456ab11b62530d3430e454917",
    ),
    (
        "scene-edited-Srgb-Avif-true",
        "99ddd48851b08eef989d2d58f35ee9fe4339deb1a481d539391e718b00652d22",
    ),
    (
        "scene-edited-DisplayP3-Tiff-false",
        "ce9ae22b44cfe0d0fcca341aa50b6b2bbb6c746c7c1bd9449810830b1debf813",
    ),
    (
        "scene-edited-DisplayP3-Png-false",
        "b1a060cd2ef92cf27dc13e843823f9d7a8f406756a7740ef6fbd1d0cceb1c14c",
    ),
    (
        "scene-edited-DisplayP3-Jpeg-false",
        "bfe345d3d6ced9d3bf475290003cc9d6715c176b8d7ef40f9208bc10ae140d21",
    ),
    (
        "scene-edited-DisplayP3-Avif-false",
        "86613c88fd1e33e8df097b368450e28c6fa3f07394ab2d2e53718b9f14170915",
    ),
    (
        "scene-edited-DisplayP3-Avif-true",
        "c25ca49e8286f417cbbecbc7357f7b94d877899512dfe47f3104162e0b5aa3ae",
    ),
    (
        "scene-edited-Rec2020-Tiff-false",
        "e016b86066e49f91c178d7e1176efa1e2a3d784925c37688311a2a89d9461f4d",
    ),
    (
        "scene-edited-Rec2020-Png-false",
        "bc0abc9d630516cf3629c68244046e8085159a821f1049d43cdc8f45739355a2",
    ),
    (
        "scene-edited-Rec2020-Jpeg-false",
        "c6ca7e5d19af9affac9bc40879ab42480e16c44d9555abccc9c6b42eaa492fc6",
    ),
    (
        "scene-edited-Rec2020-Avif-false",
        "d85ef71738e5371a56def6c61e5ebd5518df4acecbda53c85b4268302db8aff3",
    ),
    (
        "scene-edited-Rec2020-Avif-true",
        "7f6aec2a128add0e7e2df0a96137da5e71bf5de37f0bda451716a0d609488bea",
    ),
    (
        "placed-neutral-Srgb-Tiff-false",
        "3f8d9d08fc44bcf835567f8851d6a69bac3d49c8673252fc627b6bbdfe8a9f98",
    ),
    (
        "placed-neutral-Srgb-Png-false",
        "8e7ab64b40d4eacd1b68e35a88c807256a1da93031fb1535c8aeee73f16b3575",
    ),
    (
        "placed-neutral-Srgb-Jpeg-false",
        "d7636f32eacdc938731cb81bcdc603367fb6ae79c70ed69d3955d47d02b68235",
    ),
    (
        "placed-neutral-Srgb-Avif-false",
        "2c20d4fb2d277d496166c71abf726ca7917493e7043e190a4b2d80bb9c722ad6",
    ),
    (
        "placed-neutral-Srgb-Avif-true",
        "c4732e838e3ac8006500aa43fb29dc8b2d70f0865c0d4c2d6ecd56cc453b35af",
    ),
    (
        "placed-neutral-DisplayP3-Tiff-false",
        "3040f334dbacd8e5e4a1ce54a72af9be65c07193d6dc46db58551801ce45a05d",
    ),
    (
        "placed-neutral-DisplayP3-Png-false",
        "2f066d1913a59e1e91107978fde24885cd53e37b517b42f147cc3f2bdac1f46b",
    ),
    (
        "placed-neutral-DisplayP3-Jpeg-false",
        "58adfa41825b8bca936e4cd8dcbe82118640a9da79b0fc7775c39e0025a18af3",
    ),
    (
        "placed-neutral-DisplayP3-Avif-false",
        "9f61830f5ebb298427f4768b483f6913b433da4787d9e0d26d5f14f187274227",
    ),
    (
        "placed-neutral-DisplayP3-Avif-true",
        "2f044b83f8f63c2da0d7cd0a1d0fdd77144b4632c57490cdc51f63ecba857c15",
    ),
    (
        "placed-neutral-Rec2020-Tiff-false",
        "e24c672c4a1f0b2f9885107db799ee96e9a5e5a9e997cde96746ebc9964a04a0",
    ),
    (
        "placed-neutral-Rec2020-Png-false",
        "2531ad8d00c169f3e3fb55d9ef1d41d4c9b5292733f961ea59fdfaf144a001cd",
    ),
    (
        "placed-neutral-Rec2020-Jpeg-false",
        "5e28128c32dd5ff335d7f752f6386790800bb75e97fa8aeb717c8976e1dd9d90",
    ),
    (
        "placed-neutral-Rec2020-Avif-false",
        "f343f22e841502aa543f74ae0f0a6f7eb63757117c787845c8bb92e8495eefa9",
    ),
    (
        "placed-neutral-Rec2020-Avif-true",
        "66f3ffb182da3032e7b26059b2eb1cd7a67aedcd10325feb17014af1fe3b2467",
    ),
    (
        "placed-edited-Srgb-Tiff-false",
        "080a2e98764b4a80c16f581f11b3a1ea3bfc909788f592a6ac88b1463b4a3b6e",
    ),
    (
        "placed-edited-Srgb-Png-false",
        "8a92163ebc11bd664b7f9a855e11b391ae9eb0e438b0c63875b18586b5680f66",
    ),
    (
        "placed-edited-Srgb-Jpeg-false",
        "42ddef3bce3db6dcf9084e63dc6f96b3d878461d449b4180fd47d98bdb8f2268",
    ),
    (
        "placed-edited-Srgb-Avif-false",
        "2fa2aedc9e13f194cb98076940231702824c2f54b4c79fb19fa777e49de07bf2",
    ),
    (
        "placed-edited-Srgb-Avif-true",
        "69f60cc26f27bd7a852969a69f60cb225bf444f48dc4f82c782bde3106b075dc",
    ),
    (
        "placed-edited-DisplayP3-Tiff-false",
        "cb089a4f027ee867c5a65daf07d254bbab1913fd1bdf5d6a9d6156c186069408",
    ),
    (
        "placed-edited-DisplayP3-Png-false",
        "d217e01280e4f38c89946a0cd0479799c1b5de2b9cab860e0d3174f6d5d7541a",
    ),
    (
        "placed-edited-DisplayP3-Jpeg-false",
        "1617c53dbc019a20110bdbb4fa3ff75fbc0bd1a8ea3d7b88b9c1ff08ebad2bcb",
    ),
    (
        "placed-edited-DisplayP3-Avif-false",
        "00c65b75f75ffb87539395796bde3dad4c9cb32789cf7cba44e1036bdd9d987b",
    ),
    (
        "placed-edited-DisplayP3-Avif-true",
        "2913ac7abc834e0faec7011f81b0a773c33f122b3b5d856340fbdaf92e931c3f",
    ),
    (
        "placed-edited-Rec2020-Tiff-false",
        "951ddefb98ba2b6dfcd9f099d5118beab7d48021e5a08d0cb571f1a51601886e",
    ),
    (
        "placed-edited-Rec2020-Png-false",
        "60a54f3281436f07203beead84d844741465440bb6dfb55b5c88d82467738817",
    ),
    (
        "placed-edited-Rec2020-Jpeg-false",
        "3dac38113e08bd1d56bbc9a94d50d3c8428e93f7f2655d387291db9a0345240a",
    ),
    (
        "placed-edited-Rec2020-Avif-false",
        "429cf025d013168cdc26ba9e7c5d4e2a22293aaa9b3321d5d3fa518951ace763",
    ),
    (
        "placed-edited-Rec2020-Avif-true",
        "766218a7d4c1ac95d61e58827c5d25c61d8411d4e8907a9ae42f44e1d44335aa",
    ),
    (
        "display-neutral-Srgb-Tiff-false",
        "4f671781ee8e81396aa37ea28d259a47aabc7e0535509c0c1623fee1a709a72d",
    ),
    (
        "display-neutral-Srgb-Png-false",
        "68ec909874f1e9252e512c284e9b240f67ea0f503185072a10fd2ce2212e9015",
    ),
    (
        "display-neutral-Srgb-Jpeg-false",
        "8362c0b0c65e2a8a53ac6ea633052be17ce2dd497c533f395178d4e6b14d740a",
    ),
    (
        "display-neutral-Srgb-Avif-false",
        "a42813fb215da8c81fce5eb73e30e25728d30ce419c28517179363ed66d31ca4",
    ),
    (
        "display-neutral-DisplayP3-Tiff-false",
        "f1f6763f2f07200bb9de832ed964896a071e2d7d9a19fb83492b0393ca24b695",
    ),
    (
        "display-neutral-DisplayP3-Png-false",
        "967e1fd6af9a674039c07c4ef22f976e6cdc386f1be50f8384ecc36dfce6d34c",
    ),
    (
        "display-neutral-DisplayP3-Jpeg-false",
        "a546812385a72c7056bff550dd544db42a3f20b15a9e9aae578798860a6e8efe",
    ),
    (
        "display-neutral-DisplayP3-Avif-false",
        "1e6735625b673d3688bf07dbd4d8168bce4fc27260cee076029732aad2d99953",
    ),
    (
        "display-neutral-Rec2020-Tiff-false",
        "70c4480690c596fe64ad26bcb05da6f67e4ee4b282e24a4722901dec20273973",
    ),
    (
        "display-neutral-Rec2020-Png-false",
        "5ecd2ddb672a68b4a7d337d647cf928b6758dea754abee7af9a7bce7f37d732b",
    ),
    (
        "display-neutral-Rec2020-Jpeg-false",
        "c0fac5ea07a2c525f5f18c921cd17ee0135fab9fb13c3714ea33a07a36529ebc",
    ),
    (
        "display-neutral-Rec2020-Avif-false",
        "52d526ec66889f54372c3e5044cffb11ee1313633e2dabc2f137c9dfdf859d10",
    ),
    (
        "display-edited-Srgb-Tiff-false",
        "f3fecd8d54f8b00bba0f0b1e07cbd154a88b6a3f8ed15bb9bc1757b091964274",
    ),
    (
        "display-edited-Srgb-Png-false",
        "c3964b6a71daf23c65ae1a12ef94dac7ff5bd625971fb26f79b46fb1826094cc",
    ),
    (
        "display-edited-Srgb-Jpeg-false",
        "0b38dc2598715473a506e76d712989dc044140c055e71ccaef3965a357442ec3",
    ),
    (
        "display-edited-Srgb-Avif-false",
        "3fec11e1540df78ed320ccab25d0d6a23c6afaa6ace8fd4167b1a5d1f67c7a1f",
    ),
    (
        "display-edited-DisplayP3-Tiff-false",
        "b14f9e0c6569bf9099c1ed9fa6d1a75b7dec6cf00a081157823bb7f9cc2a02de",
    ),
    (
        "display-edited-DisplayP3-Png-false",
        "75e815c7e107ff2e4365cccbde87cb937312e805e34cb459289e04ab062fba71",
    ),
    (
        "display-edited-DisplayP3-Jpeg-false",
        "314aecd0b01f345c5e789ea9b6b77a7dcc2484cfecb3641d3e49cc204b598cf8",
    ),
    (
        "display-edited-DisplayP3-Avif-false",
        "b2b7b3c903836d3599589a06fe4914831fc8af43d1fce401730780359bd74155",
    ),
    (
        "display-edited-Rec2020-Tiff-false",
        "614acf138af30ffdbded631c98320b486d3d2413cb61e6f0a6f43b2404752392",
    ),
    (
        "display-edited-Rec2020-Png-false",
        "438793aa5084fc7df571d3d52ba892eaec3146ed73980a41b3df5fc6f4c5229a",
    ),
    (
        "display-edited-Rec2020-Jpeg-false",
        "ffbb4411d86bc47607a9065aad3bb9a5c0d39089f00bb35d49d64e4d905cc023",
    ),
    (
        "display-edited-Rec2020-Avif-false",
        "3e2bf7ac1bc90f84cf7c2616b842db95174d1df263e620ee7eda0ff0546a6000",
    ),
    (
        "coverage-Tiff",
        "1f0987da01b86d1143ab2063f58331d41c6007a1d73a261e890d2c39a98de92e",
    ),
    (
        "coverage-Png",
        "fdd4b33b9129b9ea3a3d12d9d652bf5b89491d87dd284f4260f5af629d1409c8",
    ),
];

#[test]
fn option_free_exports_are_byte_identical_to_the_pre_p7_build() {
    let actual = cases();
    assert_eq!(actual.len(), FROZEN.len(), "fixture set changed");
    for ((name, bytes), (frozen_name, frozen)) in actual.iter().zip(FROZEN) {
        assert_eq!(name, frozen_name);
        assert_eq!(
            &hex(&unstamped(name, bytes)),
            frozen,
            "{name} changed bytes"
        );
    }
}

#[test]
fn option_free_recipe_serialization_is_frozen() {
    // Compact and pretty JSON of an option-free recipe, recorded at 61effa01b.
    let compact = [NEUTRAL_JSON, EDITED_JSON];
    let pretty = [
        "f37631d0499ab07ddbec763359de6cbf6ee97257f85d92f5764a31c4a9853918",
        "11d49f478e72c63a4750a38f7bb41e40a1129841cde2f33219b44441da0a3f10",
    ];
    for (i, recipe) in [DevelopmentRecipe::default(), edited()].iter().enumerate() {
        assert_eq!(serde_json::to_string(recipe).unwrap(), compact[i]);
        assert_eq!(hex(&serde_json::to_vec_pretty(recipe).unwrap()), pretty[i]);
        let read: DevelopmentRecipe = serde_json::from_str(compact[i]).unwrap();
        assert_eq!(&read, recipe);
        assert!(!recipe.uses_finishing());
    }
}

const NEUTRAL_JSON: &str = r#"{"version":1,"global":{"exposure":0.0,"contrast":0.0,"highlights":0.0,"shadows":0.0,"whites":0.0,"blacks":0.0,"vibrance":0.0,"saturation":0.0,"temperature":0.0,"tint":0.0},"regions":[],"hdr":{"reference_white_nits":203.0,"peak_nits":1000.0,"quality":100,"speed":6}}"#;
const EDITED_JSON: &str = r#"{"version":1,"global":{"exposure":0.4,"contrast":18.0,"highlights":-30.0,"shadows":25.0,"whites":5.0,"blacks":-8.0,"vibrance":12.0,"saturation":6.0,"temperature":9.0,"tint":-4.0},"regions":[{"id":"e","name":"Region e","note":"","shape":{"kind":"ellipse","center":[0.3,0.4],"radius":[0.2,0.3]},"feather":0.4,"enabled":true,"adjustments":{"exposure":0.8,"contrast":0.0,"highlights":0.0,"shadows":0.0,"whites":0.0,"blacks":0.0,"vibrance":0.0,"saturation":20.0,"temperature":-15.0,"tint":0.0}},{"id":"r","name":"Region r","note":"","shape":{"kind":"rectangle","min":[0.55,0.1],"max":[0.95,0.6]},"feather":0.4,"enabled":true,"adjustments":{"exposure":-0.7,"contrast":0.0,"highlights":0.0,"shadows":0.0,"whites":0.0,"blacks":0.0,"vibrance":0.0,"saturation":20.0,"temperature":-15.0,"tint":0.0}},{"id":"p","name":"Region p","note":"","shape":{"kind":"polygon","points":[[0.1,0.9],[0.5,0.55],[0.8,0.95]]},"feather":0.4,"enabled":true,"adjustments":{"exposure":1.2,"contrast":0.0,"highlights":0.0,"shadows":0.0,"whites":0.0,"blacks":0.0,"vibrance":0.0,"saturation":20.0,"temperature":-15.0,"tint":0.0}},{"id":"off","name":"Region off","note":"","shape":{"kind":"ellipse","center":[0.5,0.5],"radius":[0.5,0.5]},"feather":0.4,"enabled":false,"adjustments":{"exposure":3.0,"contrast":0.0,"highlights":0.0,"shadows":0.0,"whites":0.0,"blacks":0.0,"vibrance":0.0,"saturation":20.0,"temperature":-15.0,"tint":0.0}}],"hdr":{"reference_white_nits":203.0,"peak_nits":1000.0,"quality":100,"speed":6}}"#;

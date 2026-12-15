//! Shared by `avif-container.rs` and `avif-exif-off.rs` (lane avif-exif):
//! every kind of AVIF the export writes, and the checks on its container.
use super::Avif;
use std::{path::Path, sync::atomic::AtomicBool};
use strehl_edit::*;

pub fn photograph() -> LinearImage {
    LinearImage {
        width: 48,
        height: 32,
        pixels: (0..48 * 32)
            .flat_map(|i| {
                let (x, y) = ((i % 48) as f32, (i / 48) as f32);
                [
                    0.02 + 0.06 * x,
                    0.05 + 0.03 * y,
                    0.3 + 0.2 * (x * 0.4).sin(),
                ]
            })
            .collect(),
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

fn words() -> ExportMetadata {
    ExportMetadata {
        artist: "Artist Name".into(),
        copyright: "© 2026 Artist Name".into(),
        description: "Weevil on moss".into(),
    }
}

/// Every kind of AVIF the export writes: each range and space, the Web
/// sizes (a resize and output sharpening take the staged path), with and
/// without words and a date, and the one-file gain map (last).
pub fn kinds() -> Vec<(String, ExportSettings, Option<ExportDateTime>)> {
    let date = ExportDateTime::from_unix_seconds(1_793_781_369, 60);
    let mut out = Vec::new();
    for hdr in [false, true] {
        for space in [
            OutputColorSpace::Srgb,
            OutputColorSpace::DisplayP3,
            OutputColorSpace::Rec2020,
        ] {
            for dated in [false, true] {
                let settings = ExportSettings {
                    format: ExportFormat::Avif,
                    color_space: space,
                    hdr,
                    quality: 80,
                    speed: 10,
                    metadata: if dated {
                        words()
                    } else {
                        ExportMetadata::default()
                    },
                    ..Default::default()
                };
                let name = format!("{space:?}-hdr{hdr}-words{dated}");
                out.push((name, settings, dated.then_some(date)));
            }
        }
        out.push((
            format!("web-hdr{hdr}"),
            ExportSettings {
                format: ExportFormat::Avif,
                color_space: OutputColorSpace::Srgb,
                hdr,
                quality: 72,
                speed: 10,
                metadata: words(),
                resize: Some(Resize {
                    long_edge: 24,
                    filter: ResizeFilter::Mitchell,
                }),
                sharpen: Some(OutputSharpening::default()),
                ..Default::default()
            },
            Some(date),
        ));
    }
    out.push((
        "gain-map".into(),
        ExportSettings {
            format: ExportFormat::Avif,
            color_space: OutputColorSpace::Rec2020,
            hdr: true,
            gain_map: true,
            quality: 80,
            speed: 10,
            metadata: words(),
            ..Default::default()
        },
        Some(date),
    ));
    out
}

pub fn write(
    dir: &Path,
    name: &str,
    settings: &ExportSettings,
    date: Option<ExportDateTime>,
) -> Vec<u8> {
    let path = dir.join(format!("{name}.avif"));
    export_image_with(
        &path,
        &photograph(),
        &DevelopmentRecipe::default(),
        settings,
        &ExportExtras {
            date_time: date,
            ..Default::default()
        },
        &AtomicBool::new(false),
    )
    .unwrap();
    std::fs::read(path).unwrap()
}

/// The TIFF block of a HEIF Exif item, when the item is framed exactly once
/// as Strehl writes it: offset 0, a little-endian TIFF header, one IFD of
/// ASCII values and nothing after the last value (with its pad byte).
pub fn framed_once(item: &[u8]) -> Result<&[u8], String> {
    if item.len() < 8 {
        return Err(format!("{} bytes is too short", item.len()));
    }
    let offset = u32::from_be_bytes(item[..4].try_into().unwrap());
    if offset != 0 {
        return Err(format!("TIFF header offset {offset:#x}, expected 0"));
    }
    let block = &item[4..];
    if &block[..4] != b"II*\0" {
        return Err(format!(
            "{:02x?} after the offset, not a TIFF header",
            &block[..4]
        ));
    }
    let ifd = u32::from_le_bytes(block[4..8].try_into().unwrap()) as usize;
    if ifd != 8 {
        return Err(format!("IFD0 at {ifd}, expected 8"));
    }
    let count = u16::from_le_bytes([block[8], block[9]]) as usize;
    let table_end = 10 + 12 * count + 4;
    if block.len() < table_end {
        return Err("the IFD runs past the block".into());
    }
    if block[table_end - 4..table_end] != [0; 4] {
        return Err("a second IFD is named".into());
    }
    let mut end = table_end;
    for i in 0..count {
        let e = &block[10 + 12 * i..22 + 12 * i];
        if u16::from_le_bytes([e[2], e[3]]) != 2 {
            return Err(format!("entry {i} is not ASCII"));
        }
        let n = u32::from_le_bytes(e[4..8].try_into().unwrap()) as usize;
        if n > 4 {
            let at = u32::from_le_bytes(e[8..12].try_into().unwrap()) as usize;
            if at < table_end || at + n > block.len() || block[at + n - 1] != 0 {
                return Err(format!(
                    "entry {i}'s value at {at}+{n} is outside the block"
                ));
            }
            end = end.max(at + n + n % 2);
        }
    }
    if end != block.len() {
        return Err(format!(
            "the block is {} bytes; its values end at {end}",
            block.len()
        ));
    }
    Ok(block)
}

/// Each item in one extent.
pub fn one_piece(avif: &Avif) -> Result<(), String> {
    for ((id, kind, _), n) in avif.items.iter().zip(&avif.extents) {
        if *n != 1 {
            return Err(format!(
                "item {id} ({}) in {n} extents",
                String::from_utf8_lossy(kind)
            ));
        }
    }
    Ok(())
}

/// The plain AVIF export's container rebuilt from the file's own AV1
/// payload and colour properties, with `exif` handed to `set_exif` as is.
pub fn rebuilt(avif: &Avif, hdr: bool, exif: Vec<u8>) -> Vec<u8> {
    use avif_serialize::{Aviffy, constants as c};
    let (primaries, transfer, matrix, full) = avif.colr.expect("colour properties");
    assert!(full);
    let mut container = Aviffy::new();
    container
        .set_color_primaries(match primaries {
            1 => c::ColorPrimaries::Bt709,
            12 => c::ColorPrimaries::DisplayP3,
            9 => c::ColorPrimaries::Bt2020,
            other => panic!("primaries {other}"),
        })
        .set_transfer_characteristics(match transfer {
            13 => c::TransferCharacteristics::Srgb,
            16 => c::TransferCharacteristics::Smpte2084,
            other => panic!("transfer {other}"),
        })
        .set_matrix_coefficients(match matrix {
            1 => c::MatrixCoefficients::Bt709,
            9 => c::MatrixCoefficients::Bt2020Ncl,
            other => panic!("matrix {other}"),
        })
        .set_full_color_range(true)
        .set_chroma_subsampling((false, false));
    if hdr {
        let (max, average) = avif.clli.expect("an HDR file states its light level");
        container.set_content_light_level(max, average);
    }
    container.set_exif(exif);
    let payload = avif.item(b"av01").expect("the image item");
    container.to_vec(payload, None, avif.size[0], avif.size[1], 10)
}

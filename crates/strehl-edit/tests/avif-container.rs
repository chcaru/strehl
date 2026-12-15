//! Lane avif-exif (2026-12-14): every AVIF export stores each item in one
//! piece, and its Exif item is framed exactly once. ffmpeg 8.1.1 refuses a
//! file whose `iloc` gives any item more than one extent (it says
//! `iloc: extent_count > 1 is not implemented`), and `avif-serialize` 0.8.9
//! writes a raw TIFF
//! block as two extents (its 4-byte offset, then the block). The default
//! (`STREHL_AVIF_EXIF` unset) is tested here; `off` in `avif-exif-off.rs`,
//! a binary of its own because the switch is read once per process.
//!
//! The file is read back through `common` (not the writer's code). The Exif
//! item must be the HEIF form: a 4-byte big-endian offset of 0, then one
//! little-endian TIFF block that ends where its last value ends. A double
//! header, a missing header or trailing bytes fail, as the planted controls
//! at the end show. Before the cure the first test failed for each of the 14
//! plain AVIF kinds ("item 3 (Exif) in 2 extents") and passed for the
//! gain-map file, which has its own writer.
mod common;

use common::avif_exif::{framed_once, kinds, one_piece, rebuilt, write};
use strehl_edit::*;

#[test]
fn every_avif_export_stores_each_item_in_one_piece() {
    assert!(finish_switches::avif_exif_one_extent(), "the default is on");
    let dir = tempfile::tempdir().unwrap();
    let mut faults = Vec::new();
    for (name, settings, date) in kinds() {
        let bytes = write(dir.path(), &name, &settings, date);
        let avif = common::read_avif(&bytes);
        if let Err(e) = one_piece(&avif) {
            faults.push(format!("{name}: {e}"));
        }
        let item = avif.item(b"Exif").expect("every AVIF carries the stamp");
        let block = match framed_once(item) {
            Ok(block) => block,
            Err(e) => {
                faults.push(format!("{name}: Exif {e}"));
                continue;
            }
        };
        // The fields, read from the block.
        let fields = common::ifd_ascii(block);
        assert!(
            fields.contains(&(305, "Strehl".into())),
            "{name}: {fields:?}"
        );
        if date.is_some() {
            assert!(fields.contains(&(315, "Artist Name".into())), "{name}");
            assert!(
                fields.contains(&(33_432, "(c) 2026 Artist Name".into())),
                "{name}: {fields:?}"
            );
            assert!(fields.iter().any(|(t, _)| *t == 306), "{name}: dated");
        } else {
            assert_eq!(fields, vec![(305, "Strehl".into())], "{name}");
        }
        if !settings.gain_map {
            // The whole file is the crate's container around the file's own
            // payload with the framed item: nothing else changed.
            let framed = [&[0u8; 4][..], block].concat();
            if rebuilt(&avif, settings.hdr, framed) != bytes {
                faults.push(format!("{name}: the file is not the framed container"));
            }
            // And the form before the cure, the raw block, gives two extents
            // and a file 8 bytes longer (one `iloc` extent: offset and
            // length), with the same Exif bytes.
            let before = rebuilt(&avif, settings.hdr, block.to_vec());
            if before.len() != bytes.len() + 8 {
                faults.push(format!(
                    "{name}: {} bytes, {} with the raw block",
                    bytes.len(),
                    before.len()
                ));
            }
            assert_eq!(
                common::read_avif(&before).item(b"Exif"),
                Some(item),
                "{name}: the same Exif bytes"
            );
        }
    }
    assert!(faults.is_empty(), "{faults:#?}");
}

/// The checks above fail on planted faults: two extents, a double header, a
/// missing header, a byte after the block and a non-zero offset.
#[test]
fn the_checks_fail_on_planted_faults() {
    let dir = tempfile::tempdir().unwrap();
    let (name, settings, date) = kinds().swap_remove(1);
    let bytes = write(dir.path(), &name, &settings, date);
    let avif = common::read_avif(&bytes);
    let item = avif.item(b"Exif").unwrap();
    let block = framed_once(item).unwrap();
    assert!(one_piece(&avif).is_ok());

    // Two extents: what avif-serialize writes for a raw TIFF block.
    let two = common::read_avif(&rebuilt(&avif, settings.hdr, block.to_vec()));
    assert_eq!(two.item(b"Exif"), Some(item));
    let fault = one_piece(&two).unwrap_err();
    assert!(fault.contains("in 2 extents"), "{fault}");

    // Framed twice: a lenient reader may skip both headers; it is broken.
    let twice = [&[0u8; 4][..], item].concat();
    assert!(
        framed_once(&twice)
            .unwrap_err()
            .contains("not a TIFF header")
    );
    // Handed to the crate framed twice, it is not recognised as framed, so
    // it is written in two extents behind a third header.
    let written = common::read_avif(&rebuilt(&avif, settings.hdr, twice));
    assert!(one_piece(&written).is_err());
    assert!(framed_once(written.item(b"Exif").unwrap()).is_err());
    // No header at all.
    assert!(framed_once(block).unwrap_err().contains("offset"));
    // A byte after the block.
    let longer = [item, &[0u8][..]].concat();
    assert!(framed_once(&longer).unwrap_err().contains("values end"));
    // A non-zero offset (legal HEIF, not what Strehl writes).
    let shifted = [&[0, 0, 0, 2, 0, 0][..], block].concat();
    assert!(framed_once(&shifted).unwrap_err().contains("offset 0x2"));
}

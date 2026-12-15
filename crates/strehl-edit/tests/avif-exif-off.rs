//! `STREHL_AVIF_EXIF=off` (lane avif-exif), in a test binary of its own: the
//! switch is read once per process. Off, the plain AVIF export stores its
//! Exif item in two extents as before the cure (the 4-byte offset, then the
//! block): exactly the container `avif-serialize` 0.8.9 makes from the raw
//! block. The gain-map file has its own writer, which does not read the
//! switch and keeps one extent.
mod common;

use common::avif_exif::{framed_once, kinds, one_piece, rebuilt, write};
use strehl_edit::*;

#[test]
fn off_writes_the_exif_item_in_two_extents_as_before() {
    // SAFETY: the only test in this binary; it sets the switch before any
    // switch is read, and nothing else reads or writes the environment.
    unsafe { std::env::set_var(finish_switches::AVIF_EXIF, "off") };
    assert!(!finish_switches::avif_exif_one_extent());
    let dir = tempfile::tempdir().unwrap();
    for (name, settings, date) in kinds() {
        let bytes = write(dir.path(), &name, &settings, date);
        let avif = common::read_avif(&bytes);
        let item = avif.item(b"Exif").expect("every AVIF carries the stamp");
        let block = framed_once(item).unwrap_or_else(|e| panic!("{name}: {e}"));
        if settings.gain_map {
            assert!(one_piece(&avif).is_ok(), "{name}");
            continue;
        }
        let exif = avif
            .items
            .iter()
            .position(|(_, kind, _)| kind == b"Exif")
            .unwrap();
        assert_eq!(avif.extents[exif], 2, "{name}");
        assert!(
            rebuilt(&avif, settings.hdr, block.to_vec()) == bytes,
            "{name}: not the raw block's container"
        );
        // The cure's form is the same file but 8 bytes, in one extent.
        let framed = [&[0u8; 4][..], block].concat();
        let cured = rebuilt(&avif, settings.hdr, framed);
        assert_eq!(cured.len() + 8, bytes.len(), "{name}");
        assert!(one_piece(&common::read_avif(&cured)).is_ok(), "{name}");
    }
}

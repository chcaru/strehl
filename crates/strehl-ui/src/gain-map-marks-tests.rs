use super::*;

fn ids(list: &[&str]) -> BTreeSet<String> {
    list.iter().map(|s| (*s).to_owned()).collect()
}

#[test]
fn marks_are_written_beside_their_file_read_back_and_removed_when_empty() {
    let dir = tempfile::tempdir().unwrap();
    let main = dir.path().join("export-presets.json");
    assert_eq!(read(&main), Marks::Absent);
    assert_eq!(
        path_beside(&main),
        dir.path().join("export-presets.gain-map.json")
    );
    let marks = write(&main, &Marks::Absent, &ids(&["a", "b"])).unwrap();
    assert_eq!(marks, Marks::of(ids(&["a", "b"])));
    assert_eq!(read(&main), marks);
    assert!(read(&main).contains("a") && !read(&main).contains("c"));
    let marks = write(&main, &marks, &BTreeSet::new()).unwrap();
    assert_eq!(marks, Marks::Absent);
    assert!(!path_beside(&main).exists());
    // The main file is never touched.
    assert!(!main.exists());
}

#[test]
fn unknown_fields_are_ignored() {
    let dir = tempfile::tempdir().unwrap();
    let main = dir.path().join("projects.json");
    std::fs::write(
        path_beside(&main),
        br#"{"format": 1, "ids": ["x"], "later": {"anything": true}}"#,
    )
    .unwrap();
    let marks = read(&main);
    assert!(marks.contains("x"));
    // Kept through a rewrite (rule 56): a newer build's field is never lost.
    let marks = write(&main, &marks, &ids(&["x", "y"])).unwrap();
    let back: serde_json::Value =
        serde_json::from_slice(&std::fs::read(path_beside(&main)).unwrap()).unwrap();
    assert_eq!(back["later"]["anything"], true);
    assert_eq!(back["ids"], serde_json::json!(["x", "y"]));
    // Emptied, the file stays for the field it still holds.
    write(&main, &marks, &BTreeSet::new()).unwrap();
    let back: serde_json::Value =
        serde_json::from_slice(&std::fs::read(path_beside(&main)).unwrap()).unwrap();
    assert_eq!(back["later"]["anything"], true);
    assert_eq!(back["ids"], serde_json::json!([]));
}

#[test]
fn a_file_this_build_cannot_read_is_kept_as_it_was() {
    let dir = tempfile::tempdir().unwrap();
    let main = dir.path().join("projects.json");
    for bytes in [&b"{ not json"[..], &br#"{"format": 2, "ids": ["x"]}"#[..]] {
        std::fs::write(path_beside(&main), bytes).unwrap();
        let marks = read(&main);
        assert!(marks.unreadable(), "{marks:?}");
        assert!(!marks.contains("x"));
        // Neither a new set nor an empty one replaces or removes it.
        for next in [ids(&["y"]), BTreeSet::new()] {
            assert_eq!(write(&main, &marks, &next).unwrap(), marks);
            assert_eq!(std::fs::read(path_beside(&main)).unwrap(), bytes);
        }
    }
}

#[test]
fn a_gain_map_file_is_recognised_by_its_brand() {
    let dir = tempfile::tempdir().unwrap();
    let ftyp = |brands: &[&[u8; 4]]| {
        let mut b = Vec::new();
        b.extend_from_slice(&((16 + 4 * brands.len()) as u32).to_be_bytes());
        b.extend_from_slice(b"ftypavif");
        b.extend_from_slice(&0u32.to_be_bytes());
        for brand in brands {
            b.extend_from_slice(*brand);
        }
        b.extend_from_slice(&[0u8; 40]);
        b
    };
    let gm = dir.path().join("gm.avif");
    std::fs::write(&gm, ftyp(&[b"avif", b"mif1", b"miaf", b"tmap"])).unwrap();
    let plain = dir.path().join("plain.avif");
    std::fs::write(&plain, ftyp(&[b"mif1", b"miaf"])).unwrap();
    // "tmap" after the ftyp box does not count.
    let later = dir.path().join("later.avif");
    let mut bytes = ftyp(&[b"mif1"]);
    bytes[30..34].copy_from_slice(b"tmap");
    std::fs::write(&later, bytes).unwrap();
    assert!(is_gain_map_file(&gm));
    assert!(!is_gain_map_file(&plain));
    assert!(!is_gain_map_file(&later));
    assert!(!is_gain_map_file(&dir.path().join("missing.avif")));
}

// ------------------------------------------------------------ where they live

use crate::export_presets::{self as presets, PresetOutput};
use crate::workspace_history::Catalog;

/// The one-file switch on this test's thread; the previous answer is put back
/// when dropped.
struct Offered(Option<bool>);
impl Offered {
    fn set(on: bool) -> Self {
        let previous = TEST_OFFERED.with(std::cell::Cell::get);
        set_offered_for_test(Some(on));
        Self(previous)
    }
}
impl Drop for Offered {
    fn drop(&mut self) {
        set_offered_for_test(self.0);
    }
}

fn mark_first_export(catalog: &mut Catalog) -> String {
    let export = &mut catalog.photo_exports[0];
    let s = &mut export.settings;
    s.format = strehl_edit::ExportFormat::Avif;
    s.color_space = strehl_edit::OutputColorSpace::Rec2020;
    s.hdr = true;
    s.gain_map = true;
    s.validate().unwrap();
    export.id.clone()
}

#[test]
fn the_catalog_never_holds_the_mark_and_its_own_file_brings_it_back() {
    let _on = Offered::set(true);
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("projects.json");
    let mut catalog = crate::library_station::tests::catalog(4, None);
    catalog.path = Some(path.clone());
    let id = mark_first_export(&mut catalog);
    catalog.save().unwrap();
    // What an older build reads: no field it does not know.
    let bytes = std::fs::read(&path).unwrap();
    assert!(!String::from_utf8_lossy(&bytes).contains("gain_map"));
    assert_eq!(read(&path), Marks::of(ids(&[id.as_str()])));
    let back = Catalog::load(Some(path.clone()));
    assert!(back.load_error.is_none());
    assert!(
        back.photo_exports
            .iter()
            .any(|e| e.id == id && e.settings.gain_map)
    );
    // With the switch off nothing is read, and a save leaves the marks alone.
    let marks_bytes = std::fs::read(path_beside(&path)).unwrap();
    {
        let _off = Offered::set(false);
        let plain = Catalog::load(Some(path.clone()));
        assert!(plain.photo_exports.iter().all(|e| !e.settings.gain_map));
        plain.save().unwrap();
        assert_eq!(std::fs::read(path_beside(&path)).unwrap(), marks_bytes);
    }
    // An older build's save (the same file without the mark, through its own
    // writer) keeps the export's id, so the mark comes back.
    let older = Catalog::load(Some(path.clone()));
    assert!(
        older
            .photo_exports
            .iter()
            .any(|e| e.id == id && e.settings.gain_map)
    );
}

#[test]
fn an_unreadable_marks_file_beside_the_catalog_is_kept_and_nothing_is_marked() {
    let _on = Offered::set(true);
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("projects.json");
    let mut catalog = crate::library_station::tests::catalog(4, None);
    catalog.path = Some(path.clone());
    catalog.save().unwrap();
    let damaged = br#"{"format": 9, "ids": ["kept"]}"#;
    std::fs::write(path_beside(&path), damaged).unwrap();
    let mut loaded = Catalog::load(Some(path.clone()));
    assert!(
        loaded.load_error.is_none(),
        "the catalog itself still opens"
    );
    assert!(loaded.gain_map_marks_unreadable());
    mark_first_export(&mut loaded);
    loaded.save().unwrap();
    assert_eq!(std::fs::read(path_beside(&path)).unwrap(), damaged);
}

#[test]
fn the_presets_never_hold_the_mark_and_their_own_file_brings_it_back() {
    let _on = Offered::set(true);
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("export-presets.json");
    let mut library = presets::Library::default();
    let mut web = None;
    for preset in &mut library.presets {
        if let PresetOutput::Image(image) = &mut preset.output
            && image.settings.format == strehl_edit::ExportFormat::Avif
        {
            image.settings.hdr = true;
            image.settings.gain_map = true;
            web = Some(preset.id.clone());
            break;
        }
    }
    let web = web.expect("a starting AVIF preset");
    let marks = write(&path, &read(&path), &preset_ids(&library)).unwrap();
    let bytes = presets::save(&path, &library, None).unwrap();
    assert!(!String::from_utf8_lossy(&bytes).contains("gain_map"));
    let mut loaded = presets::load(&path).unwrap().library;
    assert!(
        preset_ids(&loaded).is_empty(),
        "the presets file alone marks nothing"
    );
    apply_to_presets(&mut loaded, &marks);
    assert_eq!(preset_ids(&loaded), ids(&[web.as_str()]));
    assert_eq!(loaded, library);
    // A mark on a preset that is not an HDR AVIF is ignored.
    let other = loaded
        .presets
        .iter()
        .find(|p| p.id != web)
        .map(|p| p.id.clone())
        .unwrap();
    apply_to_presets(&mut loaded, &Marks::of(ids(&[other.as_str()])));
    assert!(preset_ids(&loaded).is_empty() || preset_ids(&loaded) == ids(&[other.as_str()]));
    for preset in &loaded.presets {
        if let PresetOutput::Image(image) = &preset.output {
            assert!(!image.settings.gain_map || (image.settings.hdr && preset.id == other));
        }
    }
}

#[test]
fn the_summary_and_the_estimates_say_one_file() {
    let mut library = presets::Library::default();
    let output = library
        .presets
        .iter_mut()
        .find_map(|p| match &mut p.output {
            PresetOutput::Image(i) if i.settings.format == strehl_edit::ExportFormat::Avif => {
                Some(i)
            }
            _ => None,
        })
        .unwrap();
    output.settings.hdr = true;
    let hdr = PresetOutput::Image(output.clone());
    output.settings.gain_map = true;
    let one = PresetOutput::Image(output.clone());
    let summary = crate::export_station::preset_summary(&one);
    assert!(summary.contains("HDR + SDR"), "{summary}");
    // It fits where the plain HDR summary does: no longer than it.
    assert!(
        summary.len() <= crate::export_station::preset_summary(&hdr).len(),
        "{summary}"
    );
    let size = [6000, 4000];
    assert!(
        crate::export_station::estimate_bytes(&one, size)
            > crate::export_station::estimate_bytes(&hdr, size)
    );
    assert!(
        crate::export_station::estimate_seconds(&[&one], size)
            > crate::export_station::estimate_seconds(&[&hdr], size)
    );
}

#[test]
fn an_agent_export_asks_for_one_file_only_behind_the_switch() {
    use crate::agent_interface::{resolve_export_settings, with_gain_map};
    let hdr = resolve_export_settings("avif", None, Some(true), None, None, None).unwrap();
    let sdr = resolve_export_settings("avif", None, Some(false), None, None, None).unwrap();
    {
        let _off = Offered::set(false);
        assert!(with_gain_map(hdr.clone(), Some(true)).is_err());
        assert!(!with_gain_map(hdr.clone(), None).unwrap().gain_map);
    }
    let _on = Offered::set(true);
    assert!(with_gain_map(hdr.clone(), Some(true)).unwrap().gain_map);
    assert!(
        with_gain_map(sdr, Some(true)).is_err(),
        "an SDR export has no map"
    );
    assert!(!with_gain_map(hdr, Some(false)).unwrap().gain_map);
}

#[test]
fn a_newer_builds_field_in_either_marks_file_survives_a_save() {
    let _on = Offered::set(true);
    let dir = tempfile::tempdir().unwrap();
    let newer = br#"{"format": 1, "ids": [], "newer": {"keep": [1, 2]}}"#;
    // The catalog's marks file.
    let path = dir.path().join("projects.json");
    let mut catalog = crate::library_station::tests::catalog(4, None);
    catalog.path = Some(path.clone());
    catalog.save().unwrap();
    std::fs::write(path_beside(&path), newer).unwrap();
    let mut loaded = Catalog::load(Some(path.clone()));
    let id = mark_first_export(&mut loaded);
    loaded.save().unwrap();
    let back: serde_json::Value =
        serde_json::from_slice(&std::fs::read(path_beside(&path)).unwrap()).unwrap();
    assert_eq!(back["newer"], serde_json::json!({"keep": [1, 2]}));
    assert_eq!(back["ids"], serde_json::json!([id]));
    // The presets' marks file, written under the presets' lock.
    let main = dir.path().join("export-presets.json");
    std::fs::write(path_beside(&main), newer).unwrap();
    let library = presets::Library::default();
    let web = library.presets[0].id.clone();
    let (_, marks) = presets::save_with_marks(
        &main,
        &library,
        None,
        Some(presets::MarksChange {
            base: BTreeSet::new(),
            mine: ids(&[web.as_str()]),
        }),
    )
    .unwrap();
    assert!(marks.unwrap().contains(&web));
    let back: serde_json::Value =
        serde_json::from_slice(&std::fs::read(path_beside(&main)).unwrap()).unwrap();
    assert_eq!(back["newer"], serde_json::json!({"keep": [1, 2]}));
}

#[test]
fn two_windows_marking_different_presets_keep_both_marks() {
    let dir = tempfile::tempdir().unwrap();
    let main = dir.path().join("export-presets.json");
    let library = presets::Library::default();
    let bytes = presets::save(&main, &library, None).unwrap();
    let (a, b) = (library.presets[0].id.clone(), library.presets[1].id.clone());
    // Both windows read the same presets and no marks.
    let base = read(&main).ids();
    let save = |mine: &str| {
        presets::save_with_marks(
            &main,
            &library,
            Some(&bytes),
            Some(presets::MarksChange {
                base: base.clone(),
                mine: ids(&[mine]),
            }),
        )
        .unwrap()
        .1
        .unwrap()
    };
    save(&a);
    let after = save(&b);
    assert_eq!(after.ids(), ids(&[a.as_str(), b.as_str()]));
    assert_eq!(read(&main).ids(), ids(&[a.as_str(), b.as_str()]));
    // One window then unmarks its own preset: the other's mark stays.
    let (_, left) = presets::save_with_marks(
        &main,
        &library,
        Some(&bytes),
        Some(presets::MarksChange {
            base: ids(&[a.as_str(), b.as_str()]),
            mine: ids(&[b.as_str()]),
        }),
    )
    .unwrap();
    assert_eq!(left.unwrap().ids(), ids(&[b.as_str()]));
    // A presets file another window changed is still refused, marks untouched.
    let mut other = library.clone();
    other.set_template("{subject}-{preset}").unwrap();
    presets::save(&main, &other, Some(&bytes)).unwrap();
    assert!(
        presets::save_with_marks(
            &main,
            &library,
            Some(&bytes),
            Some(presets::MarksChange {
                base: BTreeSet::new(),
                mine: ids(&[a.as_str()]),
            }),
        )
        .is_err()
    );
    assert_eq!(read(&main).ids(), ids(&[b.as_str()]));
}

#[test]
fn a_marked_preset_with_the_switch_off_says_it_wrote_hdr() {
    assert_eq!(off_note(&[]), "");
    let one = off_note(&["Web".into()]);
    assert!(
        one.contains("The Web preset asks for both in one file"),
        "{one}"
    );
    assert!(one.contains("switched off in this build"));
    assert!(one.contains("its HDR file was written"));
    let two = off_note(&["Web".into(), "Full".into()]);
    assert!(two.contains("The Web and Full presets"), "{two}");
}

//! The ways on from a settings file that cannot be read, and the routes that
//! refuse with its reason (lane qf-settings-stop).
use super::*;
use crate::agent_interface::AgentCommand;
use crate::edit_workspace::unread::{PUT_ASIDE, READ_AGAIN, SAVE_AGAIN};

/// The settings of a newer Strehl, as bytes.
fn newer() -> Vec<u8> {
    let mut newer = serde_json::to_value(made()).unwrap();
    newer["version"] = 2.into();
    serde_json::to_vec_pretty(&newer).unwrap()
}

/// The names in the photograph's folder that were put aside.
fn aside(photo: &Photo) -> Vec<String> {
    let mut names: Vec<String> = std::fs::read_dir(photo.path.parent().unwrap())
        .unwrap()
        .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
        .filter(|name| name.contains(".put-aside-"))
        .collect();
    names.sort();
    names
}

/// Develop drawn until it stands still.
fn drawn(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64) -> egui::FullOutput {
    let mut output = None;
    for _ in 0..4 {
        *time += 0.05;
        output = Some(frame(app, ctx, *time, vec![]));
    }
    output.unwrap()
}

/// Where a link is drawn: links are set in capitals.
fn link(output: &egui::FullOutput, label: &str) -> Option<egui::Rect> {
    find(output, &label.to_uppercase())
}

/// The first drawn text that holds `part`.
fn said(output: &egui::FullOutput, part: &str) -> Option<String> {
    texts(output)
        .into_iter()
        .map(|(text, _)| text)
        .find(|text| text.contains(part))
}

fn press(app: &mut StrehlApp, ctx: &egui::Context, time: &mut f64, label: &str) {
    let output = drawn(app, ctx, time);
    let at = link(&output, label).unwrap_or_else(|| panic!("{label} is not drawn"));
    *time += 0.05;
    frame(app, ctx, *time, click(at.center()));
    settle(app, ctx);
}

/// Each case says its own reason, the file's name, and offers both ways on.
#[test]
fn develop_says_why_and_offers_both_ways_on() {
    let whole = serde_json::to_vec_pretty(&made()).unwrap();
    let mut large = whole.clone();
    large.resize(2 * 1024 * 1024 + 1, b' ');
    let unknown = String::from_utf8(whole.clone())
        .unwrap()
        .replacen('{', "{\"brand_new\":1,", 1);
    for (bytes, reason) in [
        (
            newer(),
            "a newer Strehl wrote it (settings number 2; this one reads number 1)",
        ),
        (whole[..whole.len() / 2].to_vec(), "it is damaged ("),
        (large, "it is larger than the 2 MiB that Strehl reads"),
        (
            unknown.into_bytes(),
            "it holds something this Strehl does not know (",
        ),
    ] {
        let photo = Photo::new();
        std::fs::write(&photo.settings, bytes).unwrap();
        let ctx = context();
        let mut app = photo.open(&ctx);
        let output = drawn(&mut app, &ctx, &mut 0.0);
        let text = said(&output, reason).unwrap_or_else(|| panic!("not said: {reason}"));
        assert!(text.contains("result.strehl-edits.json"), "{text}");
        assert!(link(&output, READ_AGAIN).is_some() && link(&output, PUT_ASIDE).is_some());
        assert_eq!(
            app.agent_snapshot()["settings_unread"].as_str(),
            Some(text.as_str())
        );
    }
    // Settings that read say nothing.
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let output = drawn(&mut app, &ctx, &mut 0.0);
    assert!(link(&output, READ_AGAIN).is_none() && link(&output, PUT_ASIDE).is_none());
    assert!(app.agent_snapshot()["settings_unread"].is_null());
}

/// Locked for a moment: read again, all is as before.
#[cfg(windows)]
#[test]
fn a_locked_file_is_read_again_when_asked_and_all_is_as_before() {
    let photo = Photo::new();
    let hold = held_open(&photo.settings);
    let ctx = context();
    let mut app = photo.open(&ctx);
    let time = &mut 0.0;
    let output = drawn(&mut app, &ctx, time);
    assert!(said(&output, "another program has it open").is_some());
    // Asked while it is still held: the same words, and nothing moved.
    press(&mut app, &ctx, time, READ_AGAIN);
    assert!(app.editor.shown_without_settings());
    press(&mut app, &ctx, time, PUT_ASIDE);
    assert!(app.editor.shown_without_settings());
    assert!(aside(&photo).is_empty());
    let notice = app.edit_pane.develop.notice.clone().unwrap();
    assert!(notice.contains("was not put aside"), "{notice}");
    drop(hold);
    let before = std::fs::read(&photo.settings).unwrap();
    press(&mut app, &ctx, time, READ_AGAIN);
    assert!(app.editor.settings_unread.is_none());
    assert_eq!(app.editor.recipe, made());
    assert_eq!(std::fs::read(&photo.settings).unwrap(), before);
    app.start_tracked_export(photo.dir.path().join("exports/one.png"), one_png())
        .unwrap();
    settle(&mut app, &ctx);
    assert_eq!(photo.exports(), ["one.png"]);
    move_slider(&mut app, &ctx, 1.25);
    let saved: strehl_edit::DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap();
    assert_eq!((saved.global.exposure, saved.global.contrast), (1.25, 20.0));
}

/// Put aside: renamed with its own files, never over another file, and the
/// photograph can be developed again.
#[test]
fn put_aside_keeps_every_byte_and_starts_from_first_settings() {
    let photo = Photo::new();
    let bytes = newer();
    std::fs::write(&photo.settings, &bytes).unwrap();
    let relief = strehl_edit::relief_path(&photo.settings);
    std::fs::write(&relief, b"a newer relief").unwrap();
    // Names of the next seconds are taken.
    let run = photo.path.parent().unwrap();
    let now = chrono::Local::now();
    for second in 0..20 {
        let stamp = (now + chrono::Duration::seconds(second)).format("%Y-%m-%d-%H%M%S");
        let taken = run.join(format!("result.strehl-edits.put-aside-{stamp}.json"));
        std::fs::write(taken, b"taken").unwrap();
    }
    let ctx = context();
    let mut app = photo.open(&ctx);
    press(&mut app, &ctx, &mut 0.0, PUT_ASIDE);
    let names = aside(&photo);
    assert_eq!(names.len(), 22, "{names:?}");
    let mine: Vec<_> = names.iter().filter(|n| n.ends_with("-2.json")).collect();
    assert_eq!(mine.len(), 2, "{names:?}");
    for name in &names {
        let held = std::fs::read(run.join(name)).unwrap();
        let expected: &[u8] = if !mine.contains(&name) {
            b"taken"
        } else if name.starts_with("result.strehl-edits.") {
            &bytes
        } else {
            b"a newer relief"
        };
        assert_eq!(held, expected, "{name}");
    }
    assert!(!photo.settings.exists() && !relief.exists());
    let notice = app.edit_pane.develop.notice.clone().unwrap();
    assert!(notice.contains("was put aside as result.strehl-edits.put-aside-"));
    // First settings, and they save and export.
    assert!(app.editor.settings_unread.is_none());
    assert_eq!(app.editor.recipe, Default::default());
    move_slider(&mut app, &ctx, 1.25);
    let saved: strehl_edit::DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap();
    assert_eq!((saved.global.exposure, saved.global.contrast), (1.25, 0.0));
    app.start_tracked_export(photo.dir.path().join("exports/one.png"), one_png())
        .unwrap();
    settle(&mut app, &ctx);
    assert_eq!(photo.exports(), ["one.png"]);
}

/// The file was read, and another Strehl wrote it before the next save.
#[test]
fn a_file_that_a_newer_strehl_wrote_meanwhile_is_not_written_over() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let bytes = newer();
    std::fs::write(&photo.settings, &bytes).unwrap();
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), bytes);
    assert_eq!(app.editor.recipe.global.exposure, 1.25, "the change stays");
    // The person's own settings are shown, so they can be exported.
    app.start_tracked_export(photo.dir.path().join("exports/one.png"), one_png())
        .unwrap();
    settle(&mut app, &ctx);
    assert_eq!(photo.exports(), ["one.png"]);
    let time = &mut 0.0;
    let output = drawn(&mut app, &ctx, time);
    let text = said(&output, "Your changes are not saved").unwrap();
    assert!(text.contains("a newer Strehl wrote it"), "{text}");
    press(&mut app, &ctx, time, SAVE_AGAIN);
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(&mut app, &ctx);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), bytes);
    // Leaving it keeps the changes, and they are not put on by themselves.
    app.editor.ensure_saved_on_close().unwrap();
    assert_eq!(std::fs::read(&photo.settings).unwrap(), bytes);
    app.editor.path = None;
    settle(&mut app, &ctx);
    assert!(app.editor.shown_without_settings());
    assert_eq!(app.editor.recipe, Default::default());
    // Put aside: the changes come back, saved in a new file.
    press(&mut app, &ctx, time, PUT_ASIDE);
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(&mut app, &ctx);
    let names = aside(&photo);
    assert_eq!(names.len(), 1, "{names:?}");
    let run = photo.path.parent().unwrap();
    assert_eq!(std::fs::read(run.join(&names[0])).unwrap(), bytes);
    let saved: strehl_edit::DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap();
    assert_eq!((saved.global.exposure, saved.global.contrast), (1.25, 20.0));
}

/// The file was read, and another program holds it when a save runs: the save
/// is refused with the reason, and goes on when it is asked again.
#[cfg(windows)]
#[test]
fn a_file_locked_at_a_save_is_saved_when_asked_again() {
    let photo = Photo::new();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let before = std::fs::read(&photo.settings).unwrap();
    let hold = held_open(&photo.settings);
    move_slider(&mut app, &ctx, 1.25);
    drop(hold);
    assert_eq!(std::fs::read(&photo.settings).unwrap(), before);
    let time = &mut 0.0;
    let output = drawn(&mut app, &ctx, time);
    let text = said(&output, "Your changes are not saved").unwrap();
    assert!(text.contains("another program has it open"), "{text}");
    press(&mut app, &ctx, time, SAVE_AGAIN);
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    settle(&mut app, &ctx);
    assert!(app.editor.settings_unread.is_none());
    let saved: strehl_edit::DevelopmentRecipe =
        serde_json::from_slice(&std::fs::read(&photo.settings).unwrap()).unwrap();
    assert_eq!((saved.global.exposure, saved.global.contrast), (1.25, 20.0));
}

/// Every other route refuses, with the reason, and changes nothing.
#[test]
fn every_route_refuses_with_the_reason() {
    let photo = Photo::new();
    let bytes = newer();
    std::fs::write(&photo.settings, &bytes).unwrap();
    let ctx = context();
    let mut app = photo.open(&ctx);
    let folder = photo.dir.path().join("exports");
    tick_web(&mut app, &folder);
    app.result_viewer.source_size = [96, 64];
    let refused = [
        ("a version", app.save_edit_version("Mine")),
        ("the ticked files", app.start_export_batch(None)),
        (
            "one file",
            app.start_tracked_export(folder.join("one.png"), one_png()),
        ),
        (
            "the view bundle",
            app.start_view_bundle_export(folder.join("bundle")),
        ),
        ("a look", app.start_adaptive(1.0)),
        (
            "an agent's adjustments",
            app.apply_agent_command(AgentCommand::SetAdjustments {
                adjustments: made().global,
                region_id: None,
            })
            .map(|_| ()),
        ),
        (
            "an agent's relief",
            app.apply_agent_command(AgentCommand::SetRelief { strength: 0.5 })
                .map(|_| ()),
        ),
    ];
    for (what, result) in refused {
        let error = result.expect_err(what).to_string();
        assert!(error.contains("a newer Strehl wrote it"), "{what}: {error}");
    }
    settle(&mut app, &ctx);
    // A new stack would take first settings with it.
    assert_eq!(
        app.stack_start_blocker(),
        Some(crate::edit_workspace::unread::UNREAD_BLOCKER)
    );
    assert_eq!(
        app.develop_export_blocker(),
        Some(crate::edit_workspace::unread::UNREAD_BLOCKER)
    );
    app.go_station(Station::Export);
    let output = drawn(&mut app, &ctx, &mut 1.0);
    assert!(
        find(&output, crate::edit_workspace::unread::UNREAD_BLOCKER).is_some(),
        "the Export page says it"
    );
    app.go_station(Station::Develop);
    move_slider(&mut app, &ctx, 1.25);
    assert_eq!(app.editor.recipe, Default::default());
    assert!(photo.exports().is_empty() && app.catalog.photo_versions.is_empty());
    assert_eq!(std::fs::read(&photo.settings).unwrap(), bytes);
}

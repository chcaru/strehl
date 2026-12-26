//! What the review of part b found, mended: each of these failed on the code that
//! was reviewed. They are the reviewer's probes (r1, r2, r3, r9, r10, r14), with
//! what a mended window ought to say besides.
use super::*;

/// r6: the history breaks while the photograph is open and a hand works on.
#[test]
fn an_edit_that_meets_the_damage_can_be_taken_back() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let spoilt = text.replacen("{\"n\":1", "{\"n\":one", 1);
    std::fs::write(photo.history_file(), &spoilt).unwrap();
    // Two edits, one after the other, before the thread has said a word.
    for (field, value) in [(Exposure, -0.5), (Shadows, 7.0)] {
        app.handle_develop_intents(vec![station::DevelopIntent::Adjust(field, value)], 1.0);
        app.editor.commit_edit();
    }
    quiet(&mut app, &ctx);
    assert!(!app.editor.history.is_open());
    assert_eq!(app.editor.history_depths(), (2, 0));
    app.editor.flush().unwrap();
    let file = || {
        history::read_settings(&photo.settings)
            .unwrap()
            .unwrap()
            .global
    };
    assert_eq!((file().exposure, file().shadows), (-0.5, 7.0));
    // Two keys take back those two. What the damaged file holds is not theirs.
    for (exposure, shadows) in [(-0.5, 0.0), (made().global.exposure, 0.0)] {
        assert!(app.can_undo_edit(false));
        key_undo(&mut app, &ctx);
        let now = &app.editor.recipe.global;
        assert_eq!(
            (now.exposure, now.shadows, now.contrast),
            (exposure, shadows, 3.0)
        );
    }
    assert!(!app.can_undo_edit(false));
    app.editor.flush().unwrap();
    assert_eq!(file().exposure, made().global.exposure);
    let now = std::fs::read_to_string(photo.history_file()).unwrap();
    assert_eq!(now, spoilt, "nothing is added to it");
}
use std::time::{Duration, Instant};

fn person() -> Author {
    Author::person("the person")
}

/// An agent's command, as the control interface runs it.
/// Open again with the setting on, whatever the history is worth.
pub(super) fn open_on(photo: &Photo, ctx: &egui::Context) -> StrehlApp {
    let mut app = photo.open(ctx);
    app.editor = Default::default();
    app.editor.history.on = true;
    app.editor.recovery_root = Some(photo.dir.path().join("recovered-edits"));
    app.editor.open(photo.path.clone());
    settle(&mut app, ctx);
    app.result_viewer.source_size = [96, 64];
    app
}

/// A history with a step of the person's, a limit and an agent's step beyond
/// it, and then a damaged line.
fn damaged_with_a_limit(photo: &Photo) {
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut h = History::begin(&photo.settings, &on_disk).unwrap();
    h.limit(&person(), "captured", None, &Say::default())
        .unwrap();
    photo.agent(|r| r.global.tint = 9.0);
    photo.agent(|r| r.global.tint = 8.0);
    let recipe = photo.history().settings(0).unwrap();
    std::fs::write(&photo.settings, serde_json::to_vec_pretty(&recipe).unwrap()).unwrap();
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let spoilt = text.replacen("{\"n\":2", "{\"n\":two", 1);
    assert_ne!(text, spoilt);
    std::fs::write(photo.history_file(), spoilt).unwrap();
}

/// Row P2: "the agent's undo never takes back your step".
#[test]
fn r1_an_agents_undo_with_a_damaged_history() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    damaged_with_a_limit(&photo);
    let mut app = open_on(&photo, &ctx);
    assert!(!app.editor.history.is_open());
    move_slider(&mut app, &ctx, 1.0); // the person's
    app.observe_edits(&ctx);
    let said = [
        crate::agent_interface::AgentCommand::Undo {},
        crate::agent_interface::AgentCommand::Redo {},
    ]
    .map(|c| command(&mut app, &ctx, "agent r", None, c));
    assert_eq!(
        app.editor.recipe.global.exposure, 1.0,
        "the agent took back the person's step"
    );
    for said in said {
        let said = said.unwrap_err();
        assert!(said.contains("the person's alone"), "{said}");
    }
    assert!(app.undo_edit(false), "the person's own undo still works");
    assert_eq!(app.editor.recipe.global.exposure, 0.5);
}

/// Part a: a history that cannot be read whole offers nothing to an agent.
#[test]
fn r2_an_agents_export_with_a_damaged_history_and_a_limit() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    damaged_with_a_limit(&photo);
    let app = open_on(&photo, &ctx);
    let signed = app.agent_signs(
        &crate::agent_interface::AgentCommand::ExportTickedPresets {},
        Some("agent r".into()),
        None,
    );
    assert!(
        signed.is_err(),
        "the limit is gone with the line that broke"
    );
}

/// A step that comes after the photograph was read and before its thread begins.
#[test]
fn r3_a_step_between_the_loading_and_the_thread() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    photo.agent(|r| r.global.tint = 1.0);
    let mut app = photo.open(&ctx);
    app.editor = Default::default();
    app.editor.history.on = true;
    app.editor.open(photo.path.clone());
    std::thread::sleep(Duration::from_millis(1500)); // it is read; no frame yet
    photo.agent(|r| r.global.tint = 2.0);
    settle(&mut app, &ctx);
    let until = Instant::now() + Duration::from_secs(60);
    while Instant::now() < until && app.editor.recipe.global.tint != 2.0 {
        app.poll_editing(&ctx);
        std::thread::sleep(Duration::from_millis(20));
    }
    let shown = app.editor.recipe.global.tint;
    // Nothing is lost by it: the next step of the hand keeps the agent's.
    hand(&mut app, &ctx, Contrast, 3.0);
    let now = &app.editor.recipe.global;
    assert_eq!((now.tint, now.contrast), (2.0, 3.0));
    assert_eq!(shown, 2.0, "the step in the file is not shown");
}

/// An agent's first command sets the ground's key on a photograph whose history
/// the bench began and whose key this opening seeded.
#[test]
fn r9_an_agents_first_step_on_the_ground_key() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    strehl_edit::save_linear_tiff(&photo.path, &velvet()).unwrap();
    photo.agent(|r| r.global.tint = 9.0);
    let mut app = photo.open_with_history(&ctx);
    app.result_viewer.source_size = [512, 384];
    let mut recipe = app.editor.recipe.clone();
    assert!(recipe.backdrop.is_some());
    let mut key = recipe.backdrop.unwrap();
    key.enabled = false;
    recipe.backdrop = Some(key);
    let set = crate::agent_interface::AgentCommand::SetDevelop { recipe };
    let said = command(&mut app, &ctx, "agent r", None, set);
    // The window showed the key, so the agent has seen it, and its step stands.
    let done = app.editor.recipe.backdrop.is_some_and(|b| !b.enabled);
    assert!(done, "nothing was done, and the agent was told {said:?}");
    said.unwrap();
}

/// The person's hand moves a slider and an agent's command sets the same one,
/// before the window has shown the hand's step.
#[test]
fn r10_a_step_set_aside_is_told_as_done() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    let set = crate::agent_interface::AgentCommand::SetAdjustments {
        adjustments: strehl_edit::Adjustments {
            exposure: 1.5,
            contrast: 3.0,
            ..Default::default()
        },
        region_id: None,
    };
    let said = command(&mut app, &ctx, "agent r", None, set);
    let said = said.expect_err("it was told that it was done");
    assert!(said.contains("switched off"), "{said}");
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
}

/// Strehl's step for the key of an opening, and an agent's own key that landed in
/// the second before it.
#[test]
fn r14_the_openings_key_over_an_agents_key() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    strehl_edit::save_linear_tiff(&photo.path, &velvet()).unwrap();
    photo.agent(|r| r.global.tint = 9.0);
    let mut app = photo.open_with_history(&ctx);
    let mut key = app.editor.recipe.backdrop.unwrap();
    key.enabled = false;
    let step = photo.agent(|r| {
        r.backdrop = Some(key);
        r.ground_key_seeded = true;
    });
    hand(&mut app, &ctx, Exposure, -0.5);
    let history = photo.history();
    let now = history.settings(0).unwrap();
    assert!(history.steps_on(0).contains(&step));
    assert!(
        now.backdrop.is_some_and(|b| !b.enabled),
        "Strehl's key was laid over the agent's"
    );
    assert_eq!(now.global.exposure, -0.5);
    // The window, the settings file and the lines say the same.
    let file = history::read_settings(&photo.settings).unwrap().unwrap();
    assert_eq!((&file, &app.editor.recipe), (&now, &now));
    let by_strehl = |l: &&history::Line| l.by.name == "a build without a history";
    assert_eq!(history.lines().iter().filter(by_strehl).count(), 0);
}

/// A test's window reads the Capture settings in its own folder, never the ones
/// of whoever runs it.
#[test]
fn a_test_reads_no_real_capture_settings() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    for app in [photo.open(&ctx), photo.open_with_history(&ctx)] {
        let settings = app.capture.settings_path();
        assert!(settings.starts_with(photo.dir.path()), "{settings:?}");
    }
}

/// The row's reason is cut where the row ends. Pointing at the row gives it whole,
/// and says what the switch will do; so does pointing at the switch.
#[test]
fn pointing_at_a_step_gives_the_whole_reason_and_what_the_switch_does() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    ctx.style_mut(|s| {
        s.interaction.tooltip_delay = 0.0;
        s.interaction.show_tooltips_only_when_still = false;
    });
    let why = "the legs were lost in the ground at the left, and so was the last of the hair \
               on the wing cases, where the light falls off to the side of the stand";
    let mut history = History::begin(&photo.settings, &made()).unwrap();
    let mut after = history.settings(0).unwrap();
    after.global.tint = 9.0;
    let say = Say {
        why: why.into(),
        ..Say::default()
    };
    let by = Author::agent("night agent");
    let step = history.step(&by, &after, &say).unwrap().lines[0];
    let mut app = photo.open_with_history(&ctx);
    let mut point = |at: egui::Pos2| {
        let (mut texts, mut switch) = (Vec::new(), egui::Rect::NOTHING);
        for _ in 0..4 {
            let input = egui::RawInput {
                screen_rect: Some(egui::Rect::from_min_size(
                    egui::Pos2::ZERO,
                    egui::vec2(360.0, 600.0),
                )),
                events: vec![egui::Event::PointerMoved(at)],
                ..Default::default()
            };
            let out = ctx.run(input, |ctx| {
                egui::CentralPanel::default().show(ctx, |ui| {
                    switch = app.develop_history(ui)[0];
                });
            });
            texts.clear();
            for shape in &out.shapes {
                if let egui::Shape::Text(text) = &shape.shape {
                    texts.push(text.galley.job.text.clone());
                }
            }
        }
        (texts.join("|"), switch)
    };
    let (_, switch) = point(egui::pos2(350.0, 590.0));
    let does = format!("Click: step {step} is taken back. Every other step stays.");
    for at in [
        switch.center(),
        switch.right_center() + egui::vec2(90.0, 0.0),
    ] {
        let (said, _) = point(at);
        assert!(said.contains(&format!("Why: {why}")), "{at}: {said}");
        assert!(said.contains(&does), "{at}: {said}");
    }
}

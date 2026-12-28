//! The desktop on a photograph's history file (build step P2, part b). Every
//! photograph is a made one in a scratch folder, opened by the desktop's own
//! loader; the bench's hand is the same model from outside, as it is there.
//! Each check has the input that fails it.
use super::*;
use strehl_edit::history::{self, Author, History, Say, Take, history_path};

#[path = "app-edit-history-layer-tests.rs"]
mod layer;
#[path = "app-edit-history-mend-tests.rs"]
mod mend;
#[path = "app-edit-history-merge-tests.rs"]
mod merge;
#[path = "app-edit-history-review-tests.rs"]
mod review;
#[path = "app-edit-history-review-2-tests.rs"]
mod review_2;
#[path = "app-edit-history-review-3-tests.rs"]
mod review_3;
#[path = "app-edit-history-review-4-tests.rs"]
mod review_4;
#[path = "app-edit-history-round-2-tests.rs"]
mod round_2;
#[path = "app-edit-history-waits-tests.rs"]
mod waits;

/// An agent's command as the window runs it, and frames until it is answered.
fn command(
    app: &mut StrehlApp,
    ctx: &egui::Context,
    author: &str,
    why: Option<&str>,
    command: crate::agent_interface::AgentCommand,
) -> Result<serde_json::Value, String> {
    app.editor.commit_edit();
    let signer = app.agent_signs(&command, Some(author.into()), why.map(Into::into))?;
    app.editor.history.signer = Some(signer);
    let from = app.editor.history.asked();
    let result = app.apply_agent_command(command);
    let asks = app.waits_for_the_history(from);
    let data = result.map_err(|e| format!("{e:#}"))?;
    let since = std::time::Instant::now();
    while let Some(asks) = asks {
        app.poll_editing(ctx);
        if let Some(told) = app.answered_by_the_history(asks, since) {
            return told.map(|()| data);
        }
        std::thread::sleep(std::time::Duration::from_millis(3));
    }
    Ok(data)
}

impl Photo {
    /// The desktop with its setting on.
    fn open_with_history(&self, ctx: &egui::Context) -> StrehlApp {
        let mut app = self.open(ctx);
        app.editor = Default::default();
        app.editor.history.on = true;
        app.editor.recovery_root = Some(self.dir.path().join("recovered-edits"));
        app.editor.open(self.path.clone());
        settle(&mut app, ctx);
        app.result_viewer.source_size = [96, 64];
        assert!(
            app.editor.history.is_open(),
            "{:?}",
            app.editor.history.why_not
        );
        app
    }

    fn history(&self) -> History {
        History::open(&self.settings).unwrap().unwrap()
    }

    fn history_file(&self) -> PathBuf {
        history_path(&self.settings)
    }

    /// The bench's hand: the whole file read, a change laid over what stands.
    fn agent(&self, change: impl Fn(&mut strehl_edit::DevelopmentRecipe)) -> u64 {
        let on_disk = history::read_settings(&self.settings).unwrap().unwrap();
        let mut history = History::begin(&self.settings, &on_disk).unwrap();
        let mut recipe = history.settings(0).unwrap();
        change(&mut recipe);
        let done = history
            .step(&Author::agent("bench agent"), &recipe, &Say::default())
            .unwrap();
        done.lines[0]
    }

    /// The five settings files, as bytes; what is not there is empty.
    fn files(&self) -> Vec<Vec<u8>> {
        [
            self.settings.clone(),
            strehl_edit::ground_spots_path(&self.settings),
            strehl_edit::relief_path(&self.settings),
            strehl_edit::plate_path(&self.settings),
            strehl_edit::key_areas_path(&self.settings),
        ]
        .iter()
        .map(|p| std::fs::read(p).unwrap_or_default())
        .collect()
    }

    /// Every file beside the photograph.
    fn beside(&self) -> Vec<String> {
        let mut names: Vec<String> = std::fs::read_dir(self.path.parent().unwrap())
            .unwrap()
            .map(|e| e.unwrap().file_name().to_string_lossy().into_owned())
            .collect();
        names.sort();
        names
    }
}

/// Frames until nothing is on its way, the history's answers and a due save
/// among it.
fn quiet(app: &mut StrehlApp, ctx: &egui::Context) {
    settle(app, ctx);
    app.editor
        .settle_history(std::time::Duration::from_secs(20))
        .ok();
    app.editor.changed = Some(std::time::Instant::now() - std::time::Duration::from_secs(1));
    app.poll_editing(ctx);
    settle(app, ctx);
    app.editor
        .settle_history(std::time::Duration::from_secs(20))
        .ok();
    app.observe_edits(ctx);
}

/// The thread looks at the file by itself: the agent's tint comes.
fn comes(app: &mut StrehlApp, ctx: &egui::Context, tint: f32) {
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    while app.editor.recipe.global.tint != tint {
        let late = std::time::Instant::now() > until;
        assert!(!late, "the agent's work never came");
        std::thread::sleep(std::time::Duration::from_millis(20));
        app.poll_editing(ctx);
    }
    quiet(app, ctx);
}

/// A hand's edit at the window, through Develop's own intent.
fn hand(app: &mut StrehlApp, ctx: &egui::Context, field: station::AdjustmentField, value: f32) {
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(field, value)], 1.0);
    app.editor.commit_edit();
    quiet(app, ctx);
}

/// Ctrl+Z or Ctrl+Y, as egui hands it to the window.
fn key(app: &mut StrehlApp, ctx: &egui::Context, redo: bool) {
    let input = egui::RawInput {
        modifiers: egui::Modifiers::COMMAND,
        events: vec![egui::Event::Key {
            key: if redo { egui::Key::Y } else { egui::Key::Z },
            physical_key: None,
            pressed: true,
            repeat: false,
            modifiers: egui::Modifiers::COMMAND,
        }],
        ..Default::default()
    };
    let _ = ctx.run(input, |ctx| app.undo_shortcuts(ctx));
    quiet(app, ctx);
}

use station::AdjustmentField::{Contrast, Exposure, Shadows};

#[test]
fn the_keys_take_the_hands_last_step_from_under_seventy_by_an_agent() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    assert!(!photo.history_file().exists(), "a look begins no history");
    hand(&mut app, &ctx, Exposure, -0.5);
    for i in 0..70 {
        photo.agent(|r| r.global.tint = i as f32 / 2.0 + 1.0);
    }
    comes(&mut app, &ctx, 35.5);
    key(&mut app, &ctx, false);
    let now = &app.editor.recipe.global;
    assert_eq!((now.exposure, now.tint, now.contrast), (0.5, 35.5, 20.0));
    // All seventy stand, and no further undo takes one of them.
    key(&mut app, &ctx, false);
    assert!(!app.can_undo_edit(false));
    assert_eq!(photo.history().steps_on(0).len(), 70);
    key(&mut app, &ctx, true);
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    // The settings file holds what the window shows, so an older Strehl does too.
    assert_eq!(
        history::read_settings(&photo.settings).unwrap().unwrap(),
        app.editor.recipe
    );
}

#[test]
fn todays_list_fails_the_same() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open(&ctx);
    move_slider(&mut app, &ctx, -0.5);
    for i in 0..70 {
        let mut recipe = app.editor.recipe.clone();
        recipe.global.tint = i as f32 / 2.0 + 1.0;
        app.editor.replace(recipe).unwrap();
    }
    app.observe_edits(&ctx);
    while app.editor.can_undo() {
        app.editor.undo();
    }
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
}

#[test]
fn the_keys_go_on_after_a_restart_and_past_sixty_four() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    for i in 1..=70 {
        app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Shadows, i as f32)], 1.0);
        app.editor.commit_edit();
        app.observe_edits(&ctx);
    }
    quiet(&mut app, &ctx);
    app.editor.flush().unwrap();
    drop(app);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.global.shadows, 70.0);
    for i in (0..70).rev() {
        assert!(app.can_undo_edit(false), "{i}");
        key(&mut app, &ctx, false);
        assert_eq!(app.editor.recipe.global.shadows, i as f32);
    }
    assert!(!app.can_undo_edit(false));
    key(&mut app, &ctx, true);
    assert_eq!(app.editor.recipe.global.shadows, 1.0);
}

#[test]
fn a_slider_is_not_taken_from_an_agent_who_worked_meanwhile() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 10.0);
    // The hand is at the slider while the agent's step lands in the file.
    let before = app.editor.recipe.clone();
    app.editor.recipe.global.exposure = -0.25;
    app.editor.begin_edit(before, 1.0);
    let step = photo.agent(|r| r.global.tint = 6.0);
    std::thread::sleep(std::time::Duration::from_millis(1300));
    app.poll_editing(&ctx);
    assert_eq!(app.editor.recipe.global.tint, 0.0, "never under the hand");
    app.editor.commit_edit();
    quiet(&mut app, &ctx);
    let now = &app.editor.recipe.global;
    assert_eq!((now.exposure, now.tint, now.contrast), (-0.25, 6.0, 10.0));
    let history = photo.history();
    let mine = history.lines().iter().rfind(|l| l.act == "step").unwrap();
    assert_eq!(mine.changes.len(), 1, "{:?}", mine.changes);
    assert!(history.steps_on(0).contains(&step));
}

#[test]
fn step_seven_of_twelve_goes_as_if_it_had_never_been() {
    let ctx = egui::Context::default();
    // The same twelve edits, but for the one that is left out.
    let made = |skipped: Option<usize>| {
        let photo = Photo::new();
        let mut app = photo.open_with_history(&ctx);
        for i in 1..=12 {
            if Some(i) == skipped {
                continue;
            }
            let mut r = app.editor.recipe.clone();
            match i {
                3 | 7 => r.heals.push(strehl_edit::Heal {
                    center: [i as f32 / 10.0, 0.5],
                    radius: [0.05, 0.05],
                    source_offset: [0.1, 0.0],
                    enabled: true,
                }),
                5 => r.relief = 0.5,
                _ => {
                    r.global.exposure = -0.05 * i as f32;
                    r.global.shadows = i as f32;
                }
            }
            app.editor.replace(r).unwrap();
        }
        quiet(&mut app, &ctx);
        (photo, app)
    };
    let (photo, mut app) = made(None);
    let all = photo.files();
    let row = |app: &StrehlApp, n| {
        let stand = app.editor.history.stand().unwrap();
        stand.rows.iter().find(|r| r.n == n).unwrap().clone()
    };
    let seventh = photo
        .history()
        .lines()
        .iter()
        .filter(|l| l.act == "step")
        .nth(6)
        .unwrap()
        .n;
    app.editor.switch_step(&row(&app, seventh));
    quiet(&mut app, &ctx);
    let (never, _app) = made(Some(7));
    assert_eq!(photo.files(), never.files(), "byte for byte");
    assert_ne!(photo.files(), all, "and it did something");
    // A saved pile fails it: the settings before step 7 have not steps 8 to 12.
    assert_ne!(app.editor.recipe.global.shadows, 6.0);
    // The switch puts it back, to the byte.
    assert!(!row(&app, seventh).on);
    app.editor.switch_step(&row(&app, seventh));
    quiet(&mut app, &ctx);
    assert_eq!(photo.files(), all);
}

#[test]
fn off_is_today() {
    let ctx = egui::Context::default();
    let work = |on: bool| {
        let photo = Photo::new();
        let mut app = if on {
            photo.open_with_history(&ctx)
        } else {
            photo.open(&ctx)
        };
        for value in [-0.5, 0.25, 0.75] {
            app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, value)], 1.0);
            app.editor.commit_edit();
            app.observe_edits(&ctx);
        }
        assert!(app.undo_edit(false));
        quiet(&mut app, &ctx);
        app.editor.flush().unwrap();
        let depths = app.editor.history_depths();
        (photo, app.agent_snapshot(), depths)
    };
    let (off, snapshot, depths) = work(false);
    let (on, with, none) = work(true);
    // Off: undo is the list in memory, and nothing new lies beside the picture.
    assert_eq!((depths, none), ((2, 1), (0, 0)));
    assert_eq!(off.beside(), ["result.strehl-edits.json", "result.tiff"]);
    assert!(snapshot.get("history").is_none() && with.get("history").is_some());
    // On: the same settings, to the byte, and the history with its second copy. No word about
    // layers.
    assert_eq!(off.files(), on.files());
    let mut more = off.beside();
    more.insert(1, "result.strehl-history.jsonl".into());
    more.insert(2, "result.strehl-history.spare.jsonl".into());
    assert_eq!(on.beside(), more);
    // A history that the bench made is not opened, read or changed when off.
    on.agent(|r| r.global.tint = 9.0);
    let before = std::fs::read(on.history_file()).unwrap();
    let mut app = on.open(&ctx);
    assert_eq!(app.editor.recipe.global.tint, 0.0);
    move_slider(&mut app, &ctx, 1.0);
    app.editor.flush().unwrap();
    assert_eq!(std::fs::read(on.history_file()).unwrap(), before);
    drop(app);
    // What was changed there is found when the setting is on again.
    let app = on.open_with_history(&ctx);
    let now = &app.editor.recipe.global;
    assert_eq!((now.exposure, now.tint), (1.0, 9.0));
    let rows = &app.editor.history.stand().unwrap().rows;
    assert_eq!(rows.last().unwrap().who, "Strehl");
}

#[test]
fn a_damaged_history_is_left_alone_and_undo_is_todays() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    photo.agent(|r| r.global.tint = 9.0);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let spoilt = text.replacen("{\"n\":1", "{\"n\":one", 1);
    std::fs::write(photo.history_file(), &spoilt).unwrap();
    let mut app = photo.open(&ctx);
    app.editor = Default::default();
    app.editor.history.on = true;
    app.editor.open(photo.path.clone());
    settle(&mut app, &ctx);
    assert!(!app.editor.history.is_open());
    let why = app.editor.history.why_not.clone().unwrap();
    assert!(why.contains("cannot be read whole"), "{why}");
    move_slider(&mut app, &ctx, 1.0);
    app.observe_edits(&ctx);
    assert_eq!(app.editor.history_depths(), (1, 0));
    assert!(app.undo_edit(false));
    assert_eq!(app.editor.recipe.global.exposure, 0.5);
    app.editor.flush().unwrap();
    assert_eq!(
        std::fs::read_to_string(photo.history_file()).unwrap(),
        spoilt
    );
}

#[test]
fn lines_gone_for_good_are_said_and_the_window_goes_back_to_what_stands() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    let short = std::fs::read(photo.history_file()).unwrap();
    hand(&mut app, &ctx, Contrast, 5.0);
    // Both files put back from a copy, before the thread looks again.
    std::fs::write(photo.history_file(), &short).unwrap();
    std::fs::write(history::history_spare_path(&photo.settings), &short).unwrap();
    hand(&mut app, &ctx, Shadows, 9.0);
    let note = app.editor.history.note.clone().unwrap_or_default();
    assert!(note.contains("not the history that you saw"), "{note}");
    let now = &app.editor.recipe.global;
    assert_eq!((now.exposure, now.contrast, now.shadows), (-0.5, 20.0, 0.0));
    hand(&mut app, &ctx, Shadows, 9.0);
    assert_eq!(photo.history().settings(0).unwrap().global.shadows, 9.0);
}

#[test]
fn the_undo_of_another_domain_keeps_its_turn() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    // A setting of the render, then an agent's step, which takes no turn.
    let before = super::super::history::Recipe::capture(&app.controls);
    app.controls.workers += 1;
    app.edits.changed_recipe(before, 0.0);
    app.commit_recipe_edit();
    photo.agent(|r| r.global.tint = 9.0);
    let workers = app.controls.workers;
    key(&mut app, &ctx, false);
    assert_eq!(app.controls.workers, workers - 1);
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    key(&mut app, &ctx, false);
    assert_eq!(app.editor.recipe.global.exposure, 0.5);
}

#[test]
fn an_agents_command_is_signed_told_and_undone_by_its_own() {
    use crate::agent_interface::AgentCommand as C;
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    let set = |contrast: f32| C::SetAdjustments {
        adjustments: strehl_edit::Adjustments {
            exposure: -0.5,
            contrast,
            ..Default::default()
        },
        region_id: None,
    };
    let refused = app.agent_signs(&set(1.0), None, None).unwrap_err();
    assert!(refused.contains("\"author\""), "{refused}");
    let run = |app: &mut StrehlApp, c: C| command(app, &ctx, "night agent", Some("darker"), c);
    run(&mut app, set(-9.0)).unwrap();
    let line = photo.history().lines().last().unwrap().clone();
    assert_eq!(
        (line.by, line.why),
        (Author::agent("night agent"), "darker".into())
    );
    // Its undo takes its own, and then nothing of the person's.
    run(&mut app, C::Undo {}).unwrap();
    assert_eq!(app.editor.recipe.global.contrast, 20.0);
    let none = run(&mut app, C::Undo {}).unwrap_err();
    assert!(none.contains("No step by night agent is on"), "{none}");
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    let mine = photo
        .history()
        .next_undo(&Author::person("the person"), 0)
        .unwrap();
    run(
        &mut app,
        C::SwitchStep {
            step: mine,
            on: false,
        },
    )
    .unwrap_err();
    run(&mut app, C::Redo {}).unwrap();
    assert_eq!(app.editor.recipe.global.contrast, -9.0);
    // A held place: the command is refused, and the picture is what it was.
    let place = serde_json::from_value(serde_json::json!({"shape":
        {"kind": "rectangle", "min": [0.25, 0.25], "max": [0.5, 0.5]}}))
    .unwrap();
    let mut history = photo.history();
    let me = Author::person("the person");
    history
        .hold(&me, Some(place), &[], &Say::default())
        .unwrap();
    let held = run(&mut app, set(4.0)).unwrap_err();
    assert!(held.contains("a place that the person holds"), "{held}");
    assert_eq!(app.editor.recipe.global.contrast, -9.0);
    // Beyond a limit it shows, and no agent exports it.
    history
        .limit(&me, "captured", None, &Say::default())
        .unwrap();
    app.editor
        .switch_step(&app.editor.history.stand().unwrap().rows[0].clone());
    quiet(&mut app, &ctx);
    let export = app.agent_signs(&C::ExportTickedPresets {}, Some("night agent".into()), None);
    assert!(export.unwrap_err().contains("lie beyond it"));
    // The hand goes on, and its key takes its own.
    let undone = history.undo(&me, &Take::default());
    undone.unwrap_err();
}

/// A small light body on black velvet with a grain, as a camera sees it.
fn velvet() -> strehl_edit::LinearImage {
    let (width, height) = (512, 384);
    let mut seed = 7u32;
    let mut pixels = Vec::new();
    for y in 0..height {
        for x in 0..width {
            seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            let grain = (seed >> 8) as f32 / (1u32 << 23) as f32 - 1.0;
            let body = (x as f32 - 256.0).hypot(y as f32 - 192.0) < 80.0;
            pixels.extend(
                [if body {
                    0.3
                } else {
                    4e-4 * (1.0 + 0.3 * grain)
                }; 3],
            );
        }
    }
    strehl_edit::LinearImage {
        width,
        height,
        pixels,
        origin: strehl_edit::ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

#[test]
fn the_ground_key_of_an_opening_is_strehls_and_waits_for_a_hands_first_step() {
    let ctx = egui::Context::default();
    let key = |r: &strehl_edit::DevelopmentRecipe| r.backdrop.map(|b| b.key);
    let ground = Some(strehl_edit::BackdropKey::Ground);
    let photo = Photo::new();
    strehl_edit::save_linear_tiff(&photo.path, &velvet()).unwrap();
    // The bench began the history, and knows nothing of a key.
    photo.agent(|r| r.global.tint = 9.0);
    let begun = std::fs::read(photo.history_file()).unwrap();
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(
        (key(&app.editor.recipe), app.editor.recipe.global.tint),
        (ground, 9.0)
    );
    assert!(!app.can_undo_edit(false));
    assert_eq!(
        std::fs::read(photo.history_file()).unwrap(),
        begun,
        "a look writes nothing"
    );
    // What fails it: without a line of Strehl's, the file gives no key.
    assert_eq!(key(&photo.history().settings(0).unwrap()), None);
    // What an agent adds meanwhile does not take the key from the window; the
    // window then saves what it shows, and Strehl's line goes before that.
    photo.agent(|r| r.global.tint = 4.0);
    comes(&mut app, &ctx, 4.0);
    assert_eq!(
        (key(&app.editor.recipe), app.editor.recipe.global.tint),
        (ground, 4.0)
    );
    hand(&mut app, &ctx, Exposure, -0.5);
    let by = |photo: &Photo| -> Vec<String> {
        let history = photo.history();
        let steps = history.lines().iter().filter(|l| l.act == "step");
        steps.map(|l| l.by.name.clone()).collect()
    };
    let all = by(&photo);
    assert_eq!(all[2..].len(), 2, "{all:?}");
    assert_eq!(
        (all[3].as_str(), &all[2] != "the person"),
        ("the person", true)
    );
    key_undo(&mut app, &ctx);
    assert_eq!(
        (app.editor.recipe.global.exposure, key(&app.editor.recipe)),
        (0.5, ground)
    );
    assert!(!app.can_undo_edit(false), "the key is not the hand's");
    app.editor.flush().unwrap();
    drop(app);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 1.0);
    assert_eq!(
        by(&photo).len(),
        all.len() + 1,
        "and it is not seeded again"
    );
    // A history that the desktop begins has the key in its first line.
    let photo = Photo::new();
    strehl_edit::save_linear_tiff(&photo.path, &velvet()).unwrap();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    assert_eq!(by(&photo), ["the person"]);
    assert_eq!(key(&photo.history().settings(0).unwrap()), ground);
}

fn key_undo(app: &mut StrehlApp, ctx: &egui::Context) {
    key(app, ctx, false);
}

#[test]
fn work_that_comes_in_later_is_signed_by_whoever_began_it() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    let night = crate::edit_workspace::history::Signer {
        author: Author::agent("night agent"),
        why: String::new(),
        command: "a preset".into(),
    };
    app.editor.history.signer = Some(night);
    app.editor.history.work_begins("preset");
    app.editor.work_came_in();
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.work_ends("preset");
    let mut recipe = app.editor.recipe.clone();
    recipe.global.tint = 3.0;
    app.editor.replace(recipe).unwrap();
    app.editor.work_came_in();
    hand(&mut app, &ctx, Contrast, 1.0);
    let by: Vec<String> = photo.history().lines()[1..]
        .iter()
        .filter(|l| l.act == "step")
        .map(|l| l.by.name.clone())
        .collect();
    assert_eq!(by, ["the person", "night agent", "the person"]);
}

#[test]
fn the_switches_in_the_list_are_the_hands() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let step = photo.agent(|r| r.global.tint = 9.0);
    let mut app = photo.open_with_history(&ctx);
    assert_eq!(app.editor.recipe.global.tint, 9.0);
    let rects = std::cell::RefCell::new(Vec::new());
    let frame = |app: &mut StrehlApp, events: Vec<egui::Event>| {
        let input = egui::RawInput {
            screen_rect: Some(egui::Rect::from_min_size(
                egui::Pos2::ZERO,
                egui::vec2(360.0, 600.0),
            )),
            events,
            ..Default::default()
        };
        let _ = ctx.run(input, |ctx| {
            egui::CentralPanel::default().show(ctx, |ui| {
                *rects.borrow_mut() = app.develop_history(ui);
            });
        });
        rects.borrow().clone()
    };
    let switch = frame(&mut app, Vec::new())[0];
    let press = |pressed| egui::Event::PointerButton {
        pos: switch.center(),
        button: egui::PointerButton::Primary,
        pressed,
        modifiers: Default::default(),
    };
    frame(&mut app, vec![egui::Event::PointerMoved(switch.center())]);
    frame(&mut app, vec![press(true)]);
    frame(&mut app, vec![press(false)]);
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.global.tint, 0.0);
    let last = photo
        .history()
        .lines()
        .iter()
        .rfind(|l| l.act == "undo")
        .unwrap()
        .clone();
    assert_eq!(
        (last.of, last.by),
        (vec![step], Author::person("the person"))
    );
}

//! The reviewer's probes of the desktop on the history file (part b). Each test
//! says what ought to be; one that fails is a finding, and `review.md` has it.
//! To run them, put these two lines into `crates/strehl-ui/src/app-edit-history-tests.rs`,
//! after its `use` lines:
//! `#[path = "../../../experiments/agent-toolbox-build/p2b/review/window-probes.rs"]`
//! `mod review_probes;`
//! then, with a scratch LOCALAPPDATA,
//! `cargo test --locked -p strehl-ui --bins -- review_probes --nocapture`.
use super::*;
use std::time::{Duration, Instant};

fn signer(name: &str) -> crate::edit_workspace::history::Signer {
    crate::edit_workspace::history::Signer {
        author: Author::agent(name),
        why: String::new(),
    }
}

fn person() -> Author {
    Author::person("the person")
}

/// An agent's command, as the control interface runs it.
fn command(
    app: &mut StrehlApp,
    command: crate::agent_interface::AgentCommand,
) -> Result<serde_json::Value, String> {
    app.editor.commit_edit();
    app.editor.history.signer = Some(app.agent_signs(&command, Some("agent r".into()), None)?);
    let result = app.apply_agent_command(command);
    app.answered_by_the_history(result)
        .map_err(|e| format!("{e:#}"))
}

/// Open again with the setting on, whatever the history is worth.
fn open_on(photo: &Photo, ctx: &egui::Context) -> StrehlApp {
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
    let said = command(&mut app, crate::agent_interface::AgentCommand::Undo {});
    println!(
        "r1: the agent's undo said {said:?}; exposure {}",
        app.editor.recipe.global.exposure
    );
    assert_eq!(
        app.editor.recipe.global.exposure, 1.0,
        "the agent took back the person's step"
    );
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
    println!("r2: {:?}", signed.as_ref().map(|_| "the export may go"));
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
    let until = Instant::now() + Duration::from_secs(5);
    while Instant::now() < until && app.editor.recipe.global.tint != 2.0 {
        app.poll_editing(&ctx);
        std::thread::sleep(Duration::from_millis(20));
    }
    println!(
        "r3: tint after five seconds: {}",
        app.editor.recipe.global.tint
    );
    let shown = app.editor.recipe.global.tint;
    // Nothing is lost by it: the next step of the hand keeps the agent's.
    hand(&mut app, &ctx, Contrast, 3.0);
    let now = &app.editor.recipe.global;
    assert_eq!((now.tint, now.contrast), (2.0, 3.0));
    assert_eq!(shown, 2.0, "the step in the file is not shown");
}

/// Edits kept from a save that failed come back as one whole pile.
#[test]
fn r4_edits_kept_from_a_failed_save_and_an_agents_step_since() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    // Another program holds the settings file, so this save fails.
    let held = held_open(&photo.settings);
    hand(&mut app, &ctx, Exposure, -0.5);
    println!("r4: {:?}", app.editor.error);
    drop(held);
    assert_eq!(photo.history().settings(0).unwrap().global.exposure, -0.5);
    // It is looked at, then another photograph is opened, then this one.
    let other = Photo::new();
    let held = held_open(&photo.settings);
    let show = |app: &mut StrehlApp, path: &PathBuf| {
        app.image_path = Some(path.clone());
        app.result = Some(path.clone());
        app.editor.open(path.clone());
    };
    show(&mut app, &other.path);
    drop(held);
    settle(&mut app, &ctx);
    assert_eq!(app.editor.path.as_ref(), Some(&other.path));
    photo.agent(|r| r.global.tint = 9.0);
    show(&mut app, &photo.path);
    settle(&mut app, &ctx);
    quiet(&mut app, &ctx);
    let history = photo.history();
    for l in history.lines().iter().skip(1) {
        println!("r4: {} {} by {:?}: {:?}", l.n, l.act, l.by.name, l.changes);
    }
    let link = &app.editor.history;
    println!(
        "r4: tint {}; open {}, why {:?}, note {:?}, error {:?}",
        app.editor.recipe.global.tint,
        link.is_open(),
        link.why_not,
        link.note,
        app.editor.error,
    );
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    assert_eq!(
        app.editor.recipe.global.tint, 9.0,
        "the agent's step was taken back in the person's name"
    );
}

/// The stack is merged again in its own place: another master, same name.
#[test]
fn r5_a_master_made_again_in_its_place() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(96, 64, |x, y| {
        image::Rgb([(4100 + x * 400) as u16, (9000 + y * 300) as u16, 12000])
    })
    .save(&photo.path)
    .unwrap();
    let app = open_on(&photo, &ctx);
    println!("r5: {:?}", app.editor.history.why_not);
    assert!(app.editor.history.is_open(), "undo is the list of 64 again");
}

/// The history breaks while the photograph is open and a hand works on.
#[test]
fn r6_a_history_that_breaks_under_the_hand() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let spoilt = text.replacen("{\"n\":1", "{\"n\":one", 1);
    std::fs::write(photo.history_file(), &spoilt).unwrap();
    hand(&mut app, &ctx, Exposure, -0.5);
    println!(
        "r6: open {}, why {:?}, exposure {}, can undo {}, depths {:?}, error {:?}",
        app.editor.history.is_open(),
        app.editor.history.why_not,
        app.editor.recipe.global.exposure,
        app.can_undo_edit(false),
        app.editor.history_depths(),
        app.editor.error,
    );
    app.editor.flush().unwrap();
    let file = history::read_settings(&photo.settings).unwrap().unwrap();
    assert_eq!(file.global.exposure, -0.5, "the edit is in the file");
    assert_eq!(
        std::fs::read_to_string(photo.history_file()).unwrap(),
        spoilt
    );
    assert!(
        app.can_undo_edit(false),
        "the edit that met the damage cannot be taken back"
    );
}

/// Another program holds the history's lock.
struct Lock(std::fs::File);
fn lock(photo: &Photo) -> Lock {
    let file = std::fs::OpenOptions::new()
        .read(true)
        .write(true)
        .open(photo.history_file())
        .unwrap();
    file.lock().unwrap();
    Lock(file)
}

#[test]
fn r7_the_windows_thread_while_the_lock_is_held() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let timed = |what: &str, begun: Instant| {
        println!("r7: {what}: {} ms", begun.elapsed().as_millis());
        begun.elapsed()
    };
    let held = lock(&photo);
    // The person's: a slider, a key, the frames after them.
    let begun = Instant::now();
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    app.editor.commit_edit();
    app.undo_edit(false);
    for _ in 0..10 {
        app.poll_editing(&ctx);
    }
    let person = timed(
        "a slider, a key and ten looks of the window (person)",
        begun,
    );
    let begun = Instant::now();
    let set = crate::agent_interface::AgentCommand::SetAdjustments {
        adjustments: strehl_edit::Adjustments {
            tint: 5.0,
            ..Default::default()
        },
        region_id: None,
    };
    let said = command(&mut app, set);
    let agent = timed("one command of an agent", begun);
    println!("r7: it was told {said:?}");
    // The photograph is left while the lock is held for three seconds more.
    let release = std::thread::spawn(move || {
        std::thread::sleep(Duration::from_secs(3));
        drop(held.0);
    });
    let begun = Instant::now();
    let other = Photo::new();
    app.editor.open(other.path.clone());
    let leaving = timed("leaving the photograph, the lock let go after 3 s", begun);
    release.join().unwrap();
    assert!(person < Duration::from_millis(500));
    assert!(
        agent >= Duration::from_millis(1900),
        "it does not wait after all"
    );
    assert!(leaving >= Duration::from_millis(2500));
}

/// How long the window's thread stands still for one agent's command with
/// nobody at the lock, as the history grows. A growth, not a timing.
#[test]
fn r8_the_wait_of_an_agents_command_grows_with_the_history() {
    let ctx = egui::Context::default();
    for steps in [10, 1000, 5000] {
        let photo = Photo::new();
        photo.agent(|r| r.global.tint = 1.0);
        // Lines made in one go: the same step again, each with its check.
        let mut text = std::fs::read_to_string(photo.history_file()).unwrap();
        let line = text.lines().last().unwrap().to_owned();
        let mut prev = line.rsplit("\"check\":\"").next().unwrap()[..16].to_owned();
        for n in 2..steps {
            let mut v: serde_json::Value = serde_json::from_str(&line).unwrap();
            v["n"] = n.into();
            v["prev"] = prev.clone().into();
            v["seen"] = (n - 1).into();
            v["changes"][0]["was"] = ((n - 1) as f64).min(90.0).into();
            v["changes"][0]["now"] = (n as f64).min(90.0).into();
            let check = v.as_object_mut().unwrap().remove("check").unwrap();
            assert_eq!(check.as_str().unwrap().len(), 16);
            let mut body = serde_json::to_string(&v).unwrap();
            body.pop();
            use sha2::Digest as _;
            let sum = sha2::Sha256::digest(body.as_bytes());
            prev = sum[..8].iter().map(|b| format!("{b:02x}")).collect();
            text.push_str(&format!("{body},\"check\":\"{prev}\"}}\n"));
        }
        std::fs::write(photo.history_file(), &text).unwrap();
        let mut app = photo.open_with_history(&ctx);
        let noticed = &app.editor.history.stand().unwrap().noticed;
        assert!(noticed.is_empty(), "{:?}", noticed.first());
        quiet(&mut app, &ctx);
        let mut waits = Vec::new();
        for i in 0..5 {
            let begun = Instant::now();
            let set = crate::agent_interface::AgentCommand::SetAdjustments {
                adjustments: strehl_edit::Adjustments {
                    contrast: 1.0 + i as f32,
                    ..Default::default()
                },
                region_id: None,
            };
            command(&mut app, set).unwrap();
            waits.push(begun.elapsed().as_millis());
            quiet(&mut app, &ctx);
        }
        waits.sort_unstable();
        println!(
            "r8: {steps} lines, {} KB: the window stands {waits:?} ms for one command",
            text.len() / 1024
        );
    }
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
    let set = crate::agent_interface::AgentCommand::SetDevelop {
        recipe,
    };
    let said = command(&mut app, set);
    println!(
        "r9: it was told {said:?}; the note {:?}; the key is on: {:?}",
        app.editor.history.note,
        app.editor.recipe.backdrop.map(|b| b.enabled)
    );
    let done = app.editor.recipe.backdrop.is_some_and(|b| !b.enabled);
    assert!(
        done || said.is_err(),
        "nothing was done, and the agent was told that it was"
    );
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
    let said = command(&mut app, set);
    println!(
        "r10: it was told {said:?}; the note {:?}; exposure {}",
        app.editor.history.note, app.editor.recipe.global.exposure
    );
    assert!(app.editor.recipe.global.exposure == 1.5 || said.is_err());
}

/// Undo of undo of undo, with the keys and an agent between them.
#[test]
fn r11_the_keys_woven_with_an_agent() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    let see = |app: &StrehlApp| {
        let g = &app.editor.recipe.global;
        (g.exposure, g.contrast, g.shadows, g.tint)
    };
    hand(&mut app, &ctx, Exposure, -0.5);
    photo.agent(|r| r.global.tint = 1.0);
    comes(&mut app, &ctx, 1.0);
    hand(&mut app, &ctx, Contrast, 3.0);
    photo.agent(|r| r.global.tint = 2.0);
    comes(&mut app, &ctx, 2.0);
    hand(&mut app, &ctx, Shadows, 7.0);
    photo.agent(|r| r.global.tint = 3.0);
    comes(&mut app, &ctx, 3.0);
    for (redo, want) in [
        (false, (-0.5, 3.0, 0.0, 3.0)),
        (false, (-0.5, 20.0, 0.0, 3.0)),
        (true, (-0.5, 3.0, 0.0, 3.0)),
        (false, (-0.5, 20.0, 0.0, 3.0)),
        (false, (0.5, 20.0, 0.0, 3.0)),
        (true, (-0.5, 20.0, 0.0, 3.0)),
        (true, (-0.5, 3.0, 0.0, 3.0)),
        (true, (-0.5, 3.0, 7.0, 3.0)),
    ] {
        key(&mut app, &ctx, redo);
        assert_eq!(see(&app), want, "redo {redo}");
    }
    // The switch, from under a restart: the agent's middle one, twice.
    app.editor.flush().unwrap();
    drop(app);
    let mut app = photo.open_with_history(&ctx);
    let last = app.editor.history.stand().unwrap().rows.last().unwrap();
    let (n, tint) = (last.n, 3.0);
    for on in [false, true, false, true] {
        let stand = app.editor.history.stand().unwrap();
        let row = stand.rows.iter().find(|r| r.n == n).unwrap().clone();
        app.editor.switch_step(&row);
        quiet(&mut app, &ctx);
        assert_eq!(see(&app).3, if on { tint } else { 2.0 });
    }
    assert_eq!(see(&app), (-0.5, 3.0, 7.0, 3.0));
}

/// A slider of the person's on a region that an agent made: the agent's undo.
#[test]
fn r12_an_agents_undo_under_a_persons_step() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    let region: strehl_edit::RegionAdjustment = serde_json::from_value(serde_json::json!({
        "id": "shell", "name": "shell", "feather": 0.1, "enabled": true,
        "shape": {"kind": "rectangle", "min": [0.2, 0.2], "max": [0.6, 0.6]},
        "adjustments": {"exposure": 0.5}
    }))
    .unwrap();
    app.editor.history.signer = Some(signer("agent r"));
    let mut recipe = app.editor.recipe.clone();
    recipe.regions.push(region);
    app.editor.replace(recipe).unwrap();
    app.editor.work_came_in();
    quiet(&mut app, &ctx);
    let mut recipe = app.editor.recipe.clone();
    recipe.regions[0].adjustments.contrast = 4.0;
    app.editor.replace(recipe).unwrap();
    quiet(&mut app, &ctx);
    let said = command(&mut app, crate::agent_interface::AgentCommand::Undo {});
    println!("r12: {said:?}");
    assert!(said.is_err());
    assert_eq!(app.editor.recipe.regions[0].adjustments.contrast, 4.0);
}

/// A Strehl without a history saves while this window is open.
#[test]
fn r13_an_older_strehl_saves_beside_an_open_window() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let mut old = photo.open(&ctx); // the setting is off: no lock, no line
    move_slider(&mut old, &ctx, -1.0);
    old.editor.flush().unwrap();
    drop(old);
    let until = Instant::now() + Duration::from_secs(3);
    while Instant::now() < until {
        app.poll_editing(&ctx);
        std::thread::sleep(Duration::from_millis(20));
    }
    println!(
        "r13: three seconds later the window shows exposure {}",
        app.editor.recipe.global.exposure
    );
    hand(&mut app, &ctx, Shadows, 7.0);
    println!(
        "r13: after a slider here: error {:?}, note {:?}",
        app.editor.error, app.editor.history.note
    );
    let file = history::read_settings(&photo.settings).unwrap().unwrap();
    println!(
        "r13: the file has exposure {}, shadows {}",
        file.global.exposure, file.global.shadows
    );
    drop(app);
    let app = open_on(&photo, &ctx);
    let g = &app.editor.recipe.global;
    println!(
        "r13: opened again: exposure {}, contrast {}, shadows {}; error {:?}",
        g.exposure, g.contrast, g.shadows, app.editor.error
    );
    for row in &app.editor.history.stand().unwrap().rows {
        println!("r13:   {} {}: {} on {}", row.n, row.who, row.says, row.on);
    }
    assert_eq!((g.exposure, g.contrast, g.shadows), (-1.0, 3.0, 7.0));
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
    for line in history.lines().iter().filter(|l| l.act == "step") {
        println!("r14: {} {:?} {}", line.n, line.by.name, line.name);
    }
    assert!(history.steps_on(0).contains(&step));
    assert!(
        now.backdrop.is_some_and(|b| !b.enabled),
        "Strehl's key was laid over the agent's"
    );
}

/// Every save adds a line that names the steps in the file, and every such line
/// parts the steps, so each is longer than the one before it. Growth, no timing.
#[test]
fn r15_the_lines_that_say_saved_grow() {
    let photo = Photo::new();
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut h = History::begin(&photo.settings, &on_disk).unwrap();
    let mut recipe = on_disk;
    for i in 1..=800u32 {
        recipe.global.tint = (i % 90) as f32;
        h.step(&person(), &recipe, &Say::default()).unwrap();
        h.saved().unwrap(); // a hand's step, and the save half a second after it
        if [100, 200, 400, 800].contains(&i) {
            let text = std::fs::read_to_string(photo.history_file()).unwrap();
            let saved = text.lines().filter(|l| l.contains("\"do\":\"saved\""));
            let saved: usize = saved.map(str::len).sum();
            println!(
                "r15: {i} edits: {} KB, of it {} KB in the lines that say saved",
                text.len() / 1024,
                saved / 1024
            );
        }
    }
}

/// A saved pile, built and not only spoken of: the list of whole settings goes
/// back to before step 7, and that is not the photograph that never had it.
#[test]
fn r16_a_saved_pile_built_in_the_window() {
    let ctx = egui::Context::default();
    let made = |skipped: usize| {
        let photo = Photo::new();
        let mut app = photo.open(&ctx); // the setting is off: the list in memory
        for i in (1..=12).filter(|i| *i != skipped) {
            let mut r = app.editor.recipe.clone();
            match i {
                7 => r.relief = 0.5,
                _ if i % 2 == 0 => r.global.shadows = i as f32,
                _ => r.global.tint = i as f32,
            }
            app.editor.replace(r).unwrap();
        }
        quiet(&mut app, &ctx);
        (photo, app)
    };
    let (pile, mut app) = made(0);
    for _ in 0..6 {
        assert!(app.editor.undo());
    }
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.relief, 0.0, "step 7 is out");
    let (never, _app) = made(7);
    assert_ne!(pile.files(), never.files(), "the pile passes: no check");
}

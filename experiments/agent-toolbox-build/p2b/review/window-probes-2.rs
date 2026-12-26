//! The reviewer's probes of the second round and of part g. As before, each says what ought to be: one that
//! fails is a finding. Put in with two lines behind the `use` lines of `app-edit-history-tests.rs`:
//!
//! #[path = "../../../experiments/agent-toolbox-build/p2b/review/window-probes-2.rs"]
//! mod review_probes_2;
use super::merge::the_bench_says_so;
use super::review::open_on;
use super::*;
use crate::agent_interface::AgentCommand as C;
use sha2::Digest as _;
use std::time::{Duration, Instant};
use strehl_edit::history::{Master, Other, history_answer};

fn agent_r() -> Author {
    Author::agent("agent r")
}

fn picture(path: &std::path::Path, light: u16) {
    image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(96, 64, |x, y| {
        image::Rgb([light + (x * 40) as u16, light + (y * 30) as u16, light])
    })
    .save(path)
    .unwrap();
}

/// A new master in the photograph's place, with the record of its recipe.
fn merged(photo: &Photo, light: u16, recipe: &str) {
    picture(&photo.path, light);
    let sha = |bytes: &[u8]| -> String {
        let sum = sha2::Sha256::digest(bytes);
        sum.iter().map(|b| format!("{b:02x}")).collect()
    };
    let made = format!(
        "picture_sha256 = \"{}\"\nrecipe_sha256 = \"{}\"\n",
        sha(&std::fs::read(&photo.path).unwrap()),
        sha(recipe.as_bytes())
    );
    let beside = |ending: &str| format!("{}{ending}", photo.path.display());
    std::fs::write(beside(".made.toml"), made).unwrap();
    std::fs::write(beside(".recipe.toml"), recipe).unwrap();
}

/// A window with one edit of the person's, closed; then a new master. The probes were written on a folder without a
/// `master.tiff`. The author's helper of this name lays one there since the third round, so this is the older one.
fn worked_on_and_merged(photo: &Photo, ctx: &egui::Context, recipe: Option<&str>) {
    picture(&photo.path, 9000);
    let mut app = photo.open_with_history(ctx);
    hand(&mut app, ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    std::fs::copy(&photo.path, photo.path.with_file_name("the-first.tiff")).unwrap();
    match recipe {
        Some(recipe) => merged(photo, 30000, recipe),
        None => picture(&photo.path, 30000),
    }
}

fn frames(
    app: &mut StrehlApp,
    ctx: &egui::Context,
    long: Duration,
    done: impl Fn(&StrehlApp) -> bool,
) -> bool {
    let until = Instant::now() + long;
    while !done(app) {
        if Instant::now() > until {
            return false;
        }
        std::thread::sleep(Duration::from_millis(5));
        app.poll_editing(ctx);
    }
    true
}

fn source(app: &StrehlApp) -> String {
    let loaded = app.editor.loaded.as_ref();
    let name = loaded.and_then(|l| l.source.file_name());
    name.map_or("nothing".into(), |n| n.to_string_lossy().into_owned())
}

fn last_row(app: &StrehlApp) -> crate::edit_workspace::history::Row {
    let stand = app.editor.history.stand().unwrap();
    stand.rows.last().unwrap().clone()
}

fn held(photo: &Photo, long: Duration) -> std::thread::JoinHandle<()> {
    let file = std::fs::OpenOptions::new()
        .read(true)
        .write(true)
        .open(photo.history_file())
        .unwrap();
    file.lock().unwrap();
    std::thread::spawn(move || {
        std::thread::sleep(long);
        drop(file);
    })
}

/// Three masters, none with a mark. Back on the second, the person exports it.
#[test]
fn g1_the_second_of_three_unmarked_masters_can_be_exported() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    the_bench_says_so(&photo);
    std::fs::copy(&photo.path, photo.path.with_file_name("the-second.tiff")).unwrap();
    for ending in [".made.toml", ".recipe.toml"] {
        let from = format!("{}{ending}", photo.path.display());
        let to = photo
            .path
            .with_file_name(format!("the-second.tiff{ending}"));
        std::fs::copy(from, to).unwrap(); // and its record is kept with it
    }
    merged(&photo, 50000, "third = 3");
    the_bench_says_so(&photo);
    let mut app = photo.open_with_history(&ctx);
    app.editor.refuse_without_marks().unwrap();
    let last = last_row(&app);
    app.editor.switch_step(&last);
    assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| source(
        a
    ) == "the-second.tiff"));
    quiet(&mut app, &ctx);
    let said = app.editor.refuse_without_marks().map_err(|e| e.to_string());
    println!("g1: {said:?}");
    assert_eq!(said, Ok(()));
}

/// The folder as a render of the desktop leaves it: the photograph, and the scene-linear master beside it.
#[test]
fn g2_with_a_linear_master_in_the_folder() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let linear = photo.path.with_file_name("master.tiff");
    let make = |light: f32| {
        let mut image = velvet();
        image
            .pixels
            .iter_mut()
            .for_each(|v| *v = (*v * light).min(1.0));
        strehl_edit::save_linear_tiff(&linear, &image).unwrap();
        let small = image
            .pixels
            .iter()
            .map(|v| (v.sqrt() * 65535.0) as u16)
            .collect::<Vec<_>>();
        image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_raw(image.width, image.height, small)
            .unwrap()
            .save(&photo.path)
            .unwrap();
    };
    make(0.5);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.25);
    let origin = |app: &StrehlApp| {
        app.editor
            .loaded
            .as_ref()
            .map(|l| format!("{:?}", l.image.origin))
    };
    let first = (source(&app), origin(&app));
    app.editor.flush().unwrap();
    drop(app);
    // Whoever keeps the old one keeps both of its files.
    std::fs::copy(&photo.path, photo.path.with_file_name("result-before.tiff")).unwrap();
    std::fs::copy(&linear, photo.path.with_file_name("master-before.tiff")).unwrap();
    make(1.0);
    photo
        .history()
        .merged_again(&person(), &Say::default())
        .unwrap();
    let mut app = photo.open_with_history(&ctx);
    let new = (source(&app), origin(&app));
    let last = last_row(&app);
    app.editor.switch_step(&last);
    frames(&mut app, &ctx, Duration::from_secs(20), |a| {
        source(a).contains("before")
    });
    quiet(&mut app, &ctx);
    let back = (source(&app), origin(&app));
    let said = app.editor.history.stand().unwrap().of_the_picture.clone();
    println!(
        "g2: first {first:?}; merged again {new:?}; taken back {back:?}; the window says {said:?}; error {:?}",
        app.editor.error
    );
    assert_eq!(
        first.1, back.1,
        "the old picture is another kind of file than it was"
    );
}

fn person() -> Author {
    Author::person("the person")
}

/// Only a render's record or the person says that a picture is this photograph's. An agent has another door.
#[test]
fn g3_an_agent_records_a_merge_that_no_record_names() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    // Another picture in the same folder, of the same size. Its name and its print are no secret.
    let other = photo.path.with_file_name("another-beetle.tiff");
    picture(&other, 40000);
    let elsewhere = photo.dir.path().join("elsewhere");
    std::fs::create_dir_all(&elsewhere).unwrap();
    std::fs::copy(&other, elsewhere.join("result.tiff")).unwrap();
    let of = History::begin(
        &elsewhere.join("result.strehl-edits.json"),
        &Default::default(),
    )
    .unwrap();
    let whose = serde_json::to_value(of.lines()[0].whose.clone().unwrap()).unwrap();
    let forged = Other {
        kind: "merge".into(),
        what: serde_json::json!({"now": whose, "was": whose}),
        marks: Vec::new(),
        reaches: None,
        files: Vec::new(),
    };
    let done = photo.history().record(&agent_r(), &forged, &Say::default());
    println!(
        "g3: {:?}",
        done.as_ref()
            .map(|d| d.lines.clone())
            .map_err(|e| e.to_string())
    );
    let went = frames(&mut app, &ctx, Duration::from_secs(8), |a| {
        source(a) == "another-beetle.tiff"
    });
    println!("g3: the window shows {}, went {went}", source(&app));
    assert!(
        done.is_err() && !went,
        "an agent alone put another picture under the photograph's name"
    );
}

/// Another file under the old master's name, and one that differs where nobody looks.
#[test]
fn g4_a_wrong_file_under_the_old_name() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let step = the_bench_says_so(&photo);
    let first = photo.path.with_file_name("the-first.tiff");
    let mut bytes = std::fs::read(&first).unwrap();
    let at = bytes.len() / 2;
    bytes[at] ^= 0xff;
    std::fs::write(&first, bytes).unwrap();
    let mut history = photo.history();
    let take = Take {
        number: Some(step),
        ..Take::default()
    };
    history.undo(&person(), &take).unwrap();
    println!("g4: {:?}", history.master());
    assert!(matches!(history.master(), Master::Gone(_)));
    let app = photo.open_with_history(&ctx);
    assert_eq!(source(&app), "result.tiff");
    let refused = app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None);
    let refused = refused.map(|_| ()).map_err(|e| e.to_string());
    println!(
        "g4: the agent's export: {refused:?}; the person's: {:?}",
        app.editor.refuse_without_marks().is_ok()
    );
    assert!(
        refused.is_err(),
        "it would export another picture than the steps say"
    );
}

/// The lock is held for longer than an agent is made to wait. It is told so, looks, sees no change, and asks
/// again, as the answer says. One undo was meant.
#[test]
fn g5_a_command_that_was_told_busy_is_done_twice() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    let set = |app: &mut StrehlApp, tint: f32| {
        let mut adjustments = app.editor.recipe.global.clone();
        adjustments.tint = tint;
        let set = C::SetAdjustments {
            adjustments,
            region_id: None,
        };
        command(app, &ctx, "agent r", None, set).unwrap();
        quiet(app, &ctx);
    };
    for tint in [1.0, 2.0, 3.0] {
        set(&mut app, tint);
    }
    let lock = held(&photo, Duration::from_secs(13));
    let first = command(&mut app, &ctx, "agent r", None, C::Undo {});
    let looked = app.editor.recipe.global.tint;
    let told = app.editor.history.snapshot();
    let again = command(&mut app, &ctx, "agent r", None, C::Undo {});
    lock.join().unwrap();
    quiet(&mut app, &ctx);
    println!(
        "g5: first {first:?}; it looked: tint {looked}, note {:?}; again {again:?}; now {}",
        told["note"], app.editor.recipe.global.tint
    );
    assert!(
        told.to_string().contains("wait") || told.to_string().contains("busy"),
        "nothing in the snapshot says that one is still on its way"
    );
    assert_eq!(app.editor.recipe.global.tint, 2.0, "one undo was meant");
}

/// B4, the cases that the author's test leaves out: the hand is at a slider when the history closes, an agent
/// asked just before, and redo.
#[test]
fn g6_the_history_closes_under_a_drag() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let spoilt = text.replacen("\"n\":1", "\"n\":one", 1);
    std::fs::write(photo.history_file(), &spoilt).unwrap();
    // An agent's command first, then two edits of the hand, the second still under way.
    let mut adjustments = app.editor.recipe.global.clone();
    adjustments.tint = 9.0;
    app.editor.history.signer = app
        .agent_signs(&C::Undo {}, Some("agent r".into()), None)
        .ok();
    let _ = app.apply_agent_command(C::SetAdjustments {
        adjustments,
        region_id: None,
    });
    let asks = app.waits_for_the_history(0);
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Shadows, 7.0)], 1.0);
    app.editor.commit_edit();
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 2.0);
    let closed = frames(&mut app, &ctx, Duration::from_secs(5), |a| {
        !a.editor.history.is_open()
    });
    let told = asks.and_then(|a| app.answered_by_the_history(a, Instant::now()));
    app.editor.commit_edit();
    quiet(&mut app, &ctx);
    let look = |app: &StrehlApp| {
        let g = &app.editor.recipe.global;
        (g.exposure, g.contrast, g.shadows, g.tint)
    };
    println!(
        "g6: closed {closed}; the agent was told {told:?}; shown {:?}",
        look(&app)
    );
    let mut seen = vec![look(&app)];
    for redo in [false, false, false, true, true, true] {
        key(&mut app, &ctx, redo);
        seen.push(look(&app));
    }
    println!("g6: Z Z Z Y Y Y {:?}", &seen[1..]);
    assert_eq!(seen[0], (-0.5, 3.0, 7.0, 0.0));
    assert_eq!(seen[1], (0.5, 3.0, 7.0, 0.0));
    assert_eq!(seen[2], (0.5, 3.0, 0.0, 0.0));
    assert_eq!(seen[3], seen[2], "what the file holds is out of reach");
    assert_eq!(seen[5], seen[0], "and forward again");
    assert_eq!(
        std::fs::read_to_string(photo.history_file()).unwrap(),
        spoilt
    );
}

/// The file is held for longer than the model waits (20 s): an edit, away, and back at once.
#[test]
fn g7_left_under_a_lock_that_outlasts_the_wait() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let other = Photo::new();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let lock = held(&photo, Duration::from_secs(23));
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    let show = |app: &mut StrehlApp, path: &PathBuf| {
        app.image_path = Some(path.clone());
        app.result = Some(path.clone());
        app.editor.open(path.clone());
    };
    show(&mut app, &other.path);
    frames(&mut app, &ctx, Duration::from_secs(5), |a| {
        a.editor.loaded.is_some()
    });
    show(&mut app, &photo.path);
    frames(&mut app, &ctx, Duration::from_secs(60), |a| {
        a.editor.loaded.is_some() || a.editor.error.is_some() && a.editor.loading.is_none()
    });
    lock.join().unwrap();
    println!(
        "g7: loaded {}, open {}, exposure {}, error {:?}",
        app.editor.loaded.is_some(),
        app.editor.history.is_open(),
        app.editor.recipe.global.exposure,
        app.editor.error
    );
    if app.editor.loaded.is_none() {
        show(&mut app, &other.path);
        frames(&mut app, &ctx, Duration::from_secs(30), |a| {
            a.editor.loaded.is_some()
        });
        show(&mut app, &photo.path);
        frames(&mut app, &ctx, Duration::from_secs(30), |a| {
            a.editor.loaded.is_some()
        });
        println!(
            "g7: opened once more: exposure {}, error {:?}",
            app.editor.recipe.global.exposure, app.editor.error
        );
    }
    println!(
        "g7: once back: exposure {}",
        app.editor.recipe.global.exposure
    );
    let kept = |photo: &Photo| {
        let folder = photo.dir.path().join("recovered-edits");
        std::fs::read_dir(folder).map_or(0, |all| all.count())
    };
    println!(
        "g7: kept for later: {} beside this one, {} beside the other",
        kept(&photo),
        kept(&other)
    );
    // Away and back once more.
    show(&mut app, &other.path);
    frames(&mut app, &ctx, Duration::from_secs(30), |a| {
        a.editor.loaded.is_some()
    });
    show(&mut app, &photo.path);
    frames(&mut app, &ctx, Duration::from_secs(30), |a| {
        a.editor.loaded.is_some()
    });
    println!(
        "g7: away and back once more: exposure {}, error {:?}",
        app.editor.recipe.global.exposure, app.editor.error
    );
    quiet(&mut app, &ctx);
    for row in &app.editor.history.stand().unwrap().rows {
        println!("g7:   {} {}: {}", row.n, row.who, row.says);
    }
    assert_eq!(app.editor.recipe.global.exposure, -0.5, "the edit is lost");
}

/// What an earlier merge step was: with a step that is off, a limit and a damaged line.
#[test]
fn g8_every_step_stands_after_a_merge() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    hand(&mut app, &ctx, Contrast, 3.0);
    hand(&mut app, &ctx, Shadows, 7.0);
    let rows = app.editor.history.stand().unwrap().rows.clone();
    app.editor.switch_step(&rows[1]);
    quiet(&mut app, &ctx);
    let before = app.editor.recipe.clone();
    app.editor.flush().unwrap();
    drop(app);
    photo
        .history()
        .limit(&person(), "captured", None, &Say::default())
        .unwrap();
    let old = photo.history().settings(0).unwrap();
    let on = |h: &History| h.steps_on(0);
    let stood = on(&photo.history());
    merged(&photo, 30000, "second = 2");
    let step = the_bench_says_so(&photo);
    let now = photo.history();
    assert_eq!((now.settings(0).unwrap(), before), (old.clone(), old));
    assert_eq!(on(&now), [stood, vec![step]].concat());
    let beyond = now.offered(0).unwrap().1;
    println!("g8: under the limit an agent is told of {beyond:?}; the merge is {step}");
    let mut app = photo.open_with_history(&ctx);
    let refused = app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None);
    println!("g8: {:?}", refused.map(|_| ()));
    app.editor.flush().unwrap();
    app.editor.settle_history(Duration::from_secs(20)).ok();
    drop(app);
    std::thread::sleep(Duration::from_secs(2)); // its thread may be looking at the file
    // A damaged line: no step, and the file as it was.
    merged(&photo, 50000, "third = 3");
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let spoilt = text.replacen("\"n\":2", "\"n\":two", 1);
    std::fs::write(photo.history_file(), &spoilt).unwrap();
    for by in [agent_r(), person()] {
        let said = photo
            .history()
            .merged_again(&by, &Say::default())
            .unwrap_err();
        println!("g8: damaged: {said:#}");
    }
    assert_eq!(
        std::fs::read_to_string(photo.history_file()).unwrap(),
        spoilt
    );
    let app = open_on(&photo, &ctx);
    assert!(
        !app.editor.history.may_belong(),
        "no button where it is damaged"
    );
}

/// A read while an export waits for a hand at a slider.
#[test]
fn g9_a_look_is_answered_while_an_export_waits() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let door = photo.dir.path().join("door");
    app.agent.starting = Some(crate::jobs::spawn_task("test-agent-start", move |_| {
        crate::agent_interface::AgentBridge::start(&door)
    }));
    let published = photo.dir.path().join("published.json");
    app.agent_session_out = Some(published.clone());
    let until = Instant::now() + Duration::from_secs(20);
    while !published.exists() && Instant::now() < until {
        app.poll_agent(&ctx);
        std::thread::sleep(Duration::from_millis(5));
    }
    let pointer: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&published).unwrap()).unwrap();
    let session = PathBuf::from(pointer["session"].as_str().unwrap());
    let ask = |command: C, revision: Option<u64>| {
        let session = session.clone();
        std::thread::spawn(move || {
            let request = crate::agent_interface::AgentRequest {
                expected_revision: revision,
                author: Some("agent r".into()),
                why: None,
                command,
            };
            crate::agent_interface::ask_as_an_agent(&session, request).map_err(|e| e.to_string())
        })
    };
    // A hand holds a slider, and an agent's step from the bench cannot be shown for as long.
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    app.editor.drag = Some(Default::default());
    photo.agent(|r| r.global.tint = 5.0);
    let play = |app: &mut StrehlApp, long: u64, done: &dyn Fn() -> bool| {
        let begun = Instant::now();
        while !done() && begun.elapsed() < Duration::from_millis(long) {
            app.poll_agent(&ctx);
            app.poll_editing(&ctx);
            app.observe_edits(&ctx);
            std::thread::sleep(Duration::from_millis(3));
        }
        begun.elapsed()
    };
    play(&mut app, 2500, &|| false);
    let look = ask(C::Snapshot {}, None);
    play(&mut app, 5000, &|| look.is_finished());
    let revision = look.join().unwrap().unwrap().data["revision"].as_u64();
    let export = ask(C::ExportTickedPresets {}, revision);
    play(&mut app, 500, &|| export.is_finished());
    println!(
        "g9: the export waits: {}, behind {}",
        !export.is_finished(),
        app.editor.history.is_behind()
    );
    let look = ask(C::Snapshot {}, None);
    let took = play(&mut app, 15000, &|| look.is_finished());
    println!(
        "g9: a look took {} ms; the export then: {:?}",
        took.as_millis(),
        export
            .is_finished()
            .then(|| export.join().unwrap().map(|r| r.error))
    );
    assert!(took < Duration::from_secs(2), "it waits behind the export");
}

/// Eight hundred turns of three hands, each saved, one in seven taken back. Growth, no timing.
#[test]
fn g10_three_hands_and_what_the_file_weighs() {
    let photo = Photo::new();
    let on_disk = history::read_settings(&photo.settings).unwrap().unwrap();
    let mut mine = History::begin(&photo.settings, &on_disk).unwrap();
    for i in 1..=400u32 {
        let mut say = Say::default();
        let by = match i % 3 {
            0 => person(),
            1 => Author::agent("one"),
            _ => Author::agent("two"),
        };
        say.name = String::new();
        let mut now = mine.settings(0).unwrap();
        match i % 3 {
            0 => now.global.tint = (i % 90) as f32,
            1 => now.global.shadows = (i % 80) as f32,
            _ => now.global.contrast = (i % 70) as f32,
        }
        let got = mine.step(&by, &now, &say).unwrap();
        if i % 7 == 0 && !got.lines.is_empty() {
            mine.undo(
                &by,
                &Take {
                    number: Some(got.lines[0]),
                    ..Take::default()
                },
            )
            .unwrap();
        }
        let steps = mine.steps_on(0);
        let now = mine.settings(0).unwrap();
        mine.save_as(&steps, || {
            Ok(std::fs::write(&photo.settings, serde_json::to_vec(&now)?)?)
        })
        .unwrap();
        if [100, 200, 400].contains(&i) {
            let text = std::fs::read_to_string(photo.history_file()).unwrap();
            println!(
                "g10: {i} turns: {} lines, {} KB, longest line {} bytes",
                text.lines().count(),
                text.len() / 1024,
                text.lines().map(str::len).max().unwrap()
            );
        }
    }
    let _ = history_answer;
}

/// An agent's command is under way, and the person goes to another photograph. What is the agent told?
#[test]
fn g11_the_person_leaves_while_a_command_waits() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let other = Photo::new();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let lock = held(&photo, Duration::from_secs(2));
    let mut adjustments = app.editor.recipe.global.clone();
    adjustments.tint = 9.0;
    let set = C::SetAdjustments {
        adjustments,
        region_id: None,
    };
    app.editor.history.signer = app.agent_signs(&set, Some("agent r".into()), None).ok();
    let from = app.editor.history.asked();
    app.apply_agent_command(set).unwrap();
    let asks = app.waits_for_the_history(from).unwrap();
    app.image_path = Some(other.path.clone());
    app.result = Some(other.path.clone());
    app.editor.open(other.path.clone());
    let told = app.answered_by_the_history(asks, Instant::now());
    frames(&mut app, &ctx, Duration::from_secs(10), |a| {
        a.editor.loaded.is_some()
    });
    let later = app.answered_by_the_history(asks, Instant::now());
    lock.join().unwrap();
    std::thread::sleep(Duration::from_secs(1));
    let tint = photo.history().settings(0).unwrap().global.tint;
    println!(
        "g11: told at once {told:?}, once the other is there {later:?}; the step in the file: tint {tint}"
    );
    let nothing = matches!(&told, Some(Err(why)) if why.contains("Nothing was changed"));
    assert!(
        !(nothing && tint == 9.0),
        "it was told that nothing was changed, and it was"
    );
}

/// As g7, and nobody comes back before it is known that the edit could not be saved.
#[test]
fn g12_left_under_a_lock_that_outlasts_the_wait_and_back_later() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let other = Photo::new();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let lock = held(&photo, Duration::from_secs(23));
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    let show = |app: &mut StrehlApp, path: &PathBuf| {
        app.image_path = Some(path.clone());
        app.result = Some(path.clone());
        app.editor.open(path.clone());
    };
    show(&mut app, &other.path);
    frames(&mut app, &ctx, Duration::from_secs(26), |_| false);
    lock.join().unwrap();
    println!("g12: told {:?}", app.editor.error);
    show(&mut app, &photo.path);
    frames(&mut app, &ctx, Duration::from_secs(30), |a| {
        a.editor.loaded.is_some()
    });
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.global.exposure, -0.5, "the edit is lost");
}

/// After a merge is taken back, somebody writes down a step of the kind `merge` in words of his own.
#[test]
fn g13_a_step_of_that_kind_in_other_words() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let step = the_bench_says_so(&photo);
    let mut history = photo.history();
    let take = Take {
        number: Some(step),
        ..Take::default()
    };
    history.undo(&person(), &take).unwrap();
    println!("g13: {:?}", history.master());
    assert!(matches!(history.master(), Master::At(_)));
    let words = Other {
        kind: "merge".into(),
        what: serde_json::json!({"tried": "a merge at another place"}),
        marks: Vec::new(),
        reaches: None,
        files: Vec::new(),
    };
    let done = history.record(&agent_r(), &words, &Say::default());
    println!(
        "g13: {:?}, then {:?}",
        done.map(|d| d.lines).map_err(|e| e.to_string()),
        history.master()
    );
    assert!(
        matches!(history.master(), Master::At(_)),
        "the merge that is taken back is shown again"
    );
}

/// As g7, in the window that stays: the edit is refused after 20 s, and the person sees it go.
#[test]
fn g14_an_edit_refused_after_twenty_seconds_in_the_same_window() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Contrast, 3.0);
    let lock = held(&photo, Duration::from_secs(23));
    app.handle_develop_intents(vec![station::DevelopIntent::Adjust(Exposure, -0.5)], 1.0);
    app.editor.commit_edit();
    frames(&mut app, &ctx, Duration::from_secs(26), |_| false);
    lock.join().unwrap();
    println!(
        "g14: shown {}, error {:?}, note {:?}",
        app.editor.recipe.global.exposure,
        app.editor.error,
        app.editor.history.snapshot()["note"]
    );
}

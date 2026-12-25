//! What the second review found (its probes `g1` to `g13`, in
//! `experiments/agent-toolbox-build/p2b/review/window-probes-2.rs`).
use super::merge::{the_bench_says_so, worked_on_and_merged};
use super::*;
use crate::agent_interface::AgentCommand as C;
use std::time::{Duration, Instant};
use strehl_edit::history::{Master, Other};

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

fn person() -> Author {
    Author::person("the person")
}

/// The folder as a render of the desktop leaves it: the photograph, and the scene-linear master beside it.
#[test]
fn with_a_linear_master_in_the_folder() {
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
    let last = last_row(&app);
    app.editor.switch_step(&last);
    frames(&mut app, &ctx, Duration::from_secs(20), |a| {
        source(a).contains("before")
    });
    quiet(&mut app, &ctx);
    let back = (source(&app), origin(&app));
    assert_eq!(back.0, "master-before.tiff");
    assert_eq!(
        first.1, back.1,
        "the old picture is another kind of file than it was"
    );
}

/// Only a render's record or the person says that a picture is this photograph's. An agent has another door.
#[test]
fn no_agent_records_a_merge() {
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
    let went = frames(&mut app, &ctx, Duration::from_secs(8), |a| {
        source(a) == "another-beetle.tiff"
    });
    assert!(
        done.is_err() && !went,
        "an agent alone put another picture under the photograph's name"
    );
}

/// After a merge is taken back, somebody writes down a step of the kind `merge` in words of his own.
#[test]
fn a_step_of_that_kind_in_other_words() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let step = the_bench_says_so(&photo);
    let mut history = photo.history();
    let take = Take {
        number: Some(step),
        ..Take::default()
    };
    history.undo(&person(), &take).unwrap();
    assert!(matches!(history.master(), Master::At(_)));
    let words = Other {
        kind: "merge".into(),
        what: serde_json::json!({"tried": "a merge at another place"}),
        marks: Vec::new(),
        reaches: None,
        files: Vec::new(),
    };
    let _ = history.record(&agent_r(), &words, &Say::default());
    assert!(
        matches!(history.master(), Master::At(_)),
        "the merge that is taken back is shown again"
    );
}

/// Three masters, none with a mark. Back on the second, everybody may export it.
/// The person said the third to be the same without any record.
#[test]
fn the_second_of_three_unmarked_masters_can_be_exported() {
    for recorded in [true, false] {
        let (photo, ctx) = (Photo::new(), egui::Context::default());
        let record = |recipe| recorded.then_some(recipe);
        worked_on_and_merged(&photo, &ctx, record("second = 2"));
        let says_so = || {
            let mut history = photo.history();
            history.merged_again(&person(), &Say::default()).unwrap();
        };
        says_so();
        super::merge::kept_as(&photo, "the-second");
        super::merge::merged(&photo, 50000, record("third = 3"));
        says_so();
        let mut app = photo.open_with_history(&ctx);
        app.editor.refuse_without_marks().unwrap();
        let last = last_row(&app);
        app.editor.switch_step(&last);
        assert!(frames(&mut app, &ctx, Duration::from_secs(20), |a| {
            source(a) == "the-second-linear.tiff"
        }));
        quiet(&mut app, &ctx);
        app.editor.refuse_without_marks().unwrap();
        let agent = app.agent_signs(&C::ExportTickedPresets {}, Some("agent r".into()), None);
        agent.unwrap();
    }
}

/// The file is held for longer than the model waits (20 s): an edit, away, and back at once.
#[test]
fn left_under_a_lock_that_outlasts_the_wait() {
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
    if app.editor.loaded.is_none() {
        show(&mut app, &other.path);
        frames(&mut app, &ctx, Duration::from_secs(30), |a| {
            a.editor.loaded.is_some()
        });
        show(&mut app, &photo.path);
        frames(&mut app, &ctx, Duration::from_secs(30), |a| {
            a.editor.loaded.is_some()
        });
    }
    // Away and back once more.
    show(&mut app, &other.path);
    frames(&mut app, &ctx, Duration::from_secs(30), |a| {
        a.editor.loaded.is_some()
    });
    show(&mut app, &photo.path);
    frames(&mut app, &ctx, Duration::from_secs(30), |a| {
        a.editor.loaded.is_some()
    });
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.global.exposure, -0.5, "the edit is lost");
}

/// As g7, and nobody comes back before it is known that the edit could not be saved.
#[test]
fn left_under_a_lock_that_outlasts_the_wait_and_back_later() {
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
    show(&mut app, &photo.path);
    frames(&mut app, &ctx, Duration::from_secs(30), |a| {
        a.editor.loaded.is_some()
    });
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.global.exposure, -0.5, "the edit is lost");
}

/// An agent's command is under way, and the person goes to another photograph. What is the agent told?
#[test]
fn the_person_leaves_while_a_command_waits() {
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
    assert_eq!(tint, 9.0, "its thread does what was asked");
    // At once, and also when another photograph's history is open.
    for told in [told, later] {
        let told = told.expect("an answer").unwrap_err();
        assert!(told.contains("may still be written"), "{told}");
    }
}

/// again, as the answer says. One undo was meant.
#[test]
fn a_command_that_was_told_busy_is_not_done_twice() {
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
    let first = command(&mut app, &ctx, "agent r", None, C::Undo {}).unwrap_err();
    assert!(first.contains("Do not send it again"), "{first}");
    assert_eq!(app.editor.recipe.global.tint, 3.0, "nothing is shown of it");
    let told = app.editor.history.snapshot();
    assert_eq!(told["waiting"][0]["by"], "agent r");
    assert_eq!(told["waiting"][0]["command"], "undo");
    let again = command(&mut app, &ctx, "agent r", None, C::Undo {}).unwrap_err();
    assert!(again.contains("This one was not done"), "{again}");
    lock.join().unwrap();
    quiet(&mut app, &ctx);
    assert_eq!(app.editor.recipe.global.tint, 2.0, "one undo was meant");
    assert_eq!(
        app.editor.history.snapshot()["waiting"],
        serde_json::json!([])
    );
    command(&mut app, &ctx, "agent r", None, C::Undo {}).unwrap();
    assert_eq!(
        app.editor.recipe.global.tint, 1.0,
        "and now it is a new one"
    );
}

/// A read while an export waits for a hand at a slider.
#[test]
fn a_look_is_answered_while_an_export_waits() {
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
    let look = ask(C::Snapshot {}, None);
    let took = play(&mut app, 15000, &|| look.is_finished());
    assert!(took < Duration::from_secs(2), "it waits behind the export");
}

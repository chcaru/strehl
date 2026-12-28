//! No frame of the window waits for the history (B1 of the review of part b).
//! The agent is a real one: it asks through the local bridge, from a thread of
//! its own, and the window plays frames until it is answered.
use super::*;
use crate::agent_interface::{AgentCommand as C, AgentReply, AgentRequest};
use std::time::{Duration, Instant};

/// Far above a frame and far below what one waited before: 2 s for a command and
/// as long as the lock is held for leaving. The line of 50 ms is looked at in a
/// running desktop (`waits.py`), not in a test beside a compiler.
const SHORT: Duration = Duration::from_millis(500);

/// Another program holds the history's lock, for so long.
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

/// The window with an agent at its door.
struct Desk {
    app: StrehlApp,
    ctx: egui::Context,
    session: PathBuf,
    longest: Duration,
}

impl Desk {
    fn new(photo: &Photo) -> Self {
        let ctx = egui::Context::default();
        let mut app = photo.open_with_history(&ctx);
        let door = photo.dir.path().join("door");
        app.agent.starting = Some(crate::jobs::spawn_task("test-agent-start", move |_| {
            crate::agent_interface::AgentBridge::start(&door)
        }));
        let published = photo.dir.path().join("published.json");
        app.agent_session_out = Some(published.clone());
        let mut desk = Self {
            app,
            ctx,
            session: PathBuf::new(),
            longest: Duration::ZERO,
        };
        desk.until(|_| published.exists());
        let pointer = std::fs::read(&published).unwrap();
        let pointer: serde_json::Value = serde_json::from_slice(&pointer).unwrap();
        desk.session = pointer["session"].as_str().unwrap().into();
        desk
    }

    fn frame(&mut self) {
        let begun = Instant::now();
        self.app.poll_agent(&self.ctx);
        self.app.poll_editing(&self.ctx);
        self.app.observe_edits(&self.ctx);
        self.longest = self.longest.max(begun.elapsed());
        std::thread::sleep(Duration::from_millis(3));
    }

    fn until(&mut self, done: impl Fn(&StrehlApp) -> bool) {
        let until = Instant::now() + Duration::from_secs(60);
        while !done(&self.app) {
            let why = &self.app.editor.history.why_not;
            assert!(Instant::now() < until, "it never came ({why:?})");
            self.frame();
        }
    }

    /// One command, asked on what the window shows now. It is on its way.
    fn send(&self, command: C) -> std::thread::JoinHandle<AgentReply> {
        let session = self.session.clone();
        let read_only = command.is_read_only();
        std::thread::spawn(move || {
            let ask = |command, expected_revision, author: Option<&str>| {
                let request = AgentRequest {
                    expected_revision,
                    author: author.map(Into::into),
                    why: None,
                    command,
                };
                crate::agent_interface::ask_as_an_agent(&session, request).unwrap()
            };
            loop {
                let now = ask(C::Snapshot {}, None, None);
                if read_only {
                    return now;
                }
                let revision = now.data["revision"].as_u64();
                let reply = ask(command.clone(), revision, Some("agent w"));
                // A hand moved in between: it is asked again.
                if !reply
                    .error
                    .as_deref()
                    .is_some_and(|e| e.contains("Workspace changed"))
                {
                    return reply;
                }
            }
        })
    }

    fn answer(&mut self, reply: std::thread::JoinHandle<AgentReply>) -> AgentReply {
        self.until(|_| reply.is_finished());
        reply.join().unwrap()
    }
}

fn tint(photo: &Photo, tint: f32) -> C {
    let mut adjustments = photo.history().settings(0).unwrap().global;
    adjustments.tint = tint;
    C::SetAdjustments {
        adjustments,
        region_id: None,
    }
}

#[test]
fn no_frame_waits_for_an_agents_command_and_the_hand_goes_on() {
    let photo = Photo::new();
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Contrast, 3.0);
    let set = tint(&photo, 5.0);
    let lock = held(&photo, Duration::from_secs(3));
    let reply = desk.send(set);
    desk.longest = Duration::ZERO;
    let asked = desk.app.editor.history.asked();
    desk.until(|app| app.editor.history.asked() > asked);
    // While it waits, a hand drags and lets go, and somebody only looks.
    let look = desk.send(C::Snapshot {});
    for i in 1..=20 {
        let to = station::DevelopIntent::Adjust(Exposure, -0.05 * i as f32);
        desk.app
            .handle_develop_intents(vec![to], f64::from(i) * 0.02);
        desk.frame();
        let shown = &desk.app.editor.recipe.global;
        assert_eq!(shown.exposure, -0.05 * i as f32, "the hand's slider");
        assert_eq!(shown.tint, made().global.tint, "it does not stand yet");
    }
    desk.app.editor.commit_edit();
    desk.answer(look);
    assert!(
        !lock.is_finished(),
        "a look was answered while the lock is held"
    );
    assert!(!reply.is_finished());
    let said = desk.answer(reply);
    assert_eq!(said.error, None);
    lock.join().unwrap();
    desk.until(|app| !app.editor.history.is_behind() && app.editor.recipe.global.tint == 5.0);
    assert!(desk.longest < SHORT, "a frame took {:?}", desk.longest);
    quiet(&mut desk.app, &desk.ctx);
    // Both stand, and the hand's step holds the hand's slider and nothing else.
    let (now, history) = (&desk.app.editor.recipe, photo.history());
    assert_eq!((now.global.exposure, now.global.tint), (-1.0, 5.0));
    assert_eq!(history.settings(0).unwrap(), *now);
    let mine: Vec<_> = history
        .lines()
        .iter()
        .filter(|l| l.act == "step" && l.by.name == "the person")
        .collect();
    let last = mine.last().unwrap();
    assert_eq!(last.changes.len(), 1, "{:?}", last.changes);
    assert_eq!(last.changes[0].at, "/global/exposure");
}

/// A command that is refused after a hand went on takes nothing of the hand's
/// along, and leaves nothing of its own in the hand's step.
#[test]
fn a_refused_command_leaves_nothing_in_the_hands_next_step() {
    let photo = Photo::new();
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Contrast, 3.0);
    let place = serde_json::from_value(serde_json::json!({"shape":
        {"kind": "rectangle", "min": [0.25, 0.25], "max": [0.5, 0.5]}}))
    .unwrap();
    let me = Author::person("the person");
    let mut history = photo.history();
    history
        .hold(&me, Some(place), &[], &Say::default())
        .unwrap();
    let set = tint(&photo, 5.0);
    let lock = held(&photo, Duration::from_secs(1));
    let reply = desk.send(set);
    let asked = desk.app.editor.history.asked();
    desk.until(|app| app.editor.history.asked() > asked);
    let to = station::DevelopIntent::Adjust(Exposure, -0.5);
    desk.app.handle_develop_intents(vec![to], 1.0);
    desk.app.editor.commit_edit();
    let said = desk.answer(reply).error.expect("the place is held");
    assert!(said.contains("a place that the person holds"), "{said}");
    lock.join().unwrap();
    quiet(&mut desk.app, &desk.ctx);
    let now = photo.history().settings(0).unwrap();
    assert_eq!((now.global.exposure, now.global.tint), (-0.5, 0.0));
    assert_eq!(desk.app.editor.recipe, now);
}

/// Two commands one after the other: the second is run when the first stands.
#[test]
fn commands_keep_their_order_and_each_hears_its_own_answer() {
    let photo = Photo::new();
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Contrast, 3.0);
    let first = desk.send(tint(&photo, 5.0));
    assert_eq!(desk.answer(first).error, None);
    let undo = desk.send(C::Undo {});
    assert_eq!(desk.answer(undo).error, None);
    assert_eq!(desk.app.editor.recipe.global.tint, 0.0);
    let none = desk.send(C::Undo {});
    let none = desk.answer(none).error.expect("it has none left");
    assert!(none.contains("No step by agent w is on"), "{none}");
    // A region that it makes is selected once it stands.
    let shape = serde_json::json!({"operation": "annotate", "annotation": {"id": "shell",
        "label": "the shell", "kind": "other",
        "region": {"kind": "ellipse", "center": [0.5, 0.5], "radius": [0.2, 0.2]}}});
    let reply = desk.send(serde_json::from_value(shape).unwrap());
    assert_eq!(desk.answer(reply).error, None);
    assert_eq!(desk.app.editor.selected.as_deref(), Some("shell"));
}

/// Two write one history. A command that was written on an older look is refused, so it takes
/// back nothing that came in between; and a step that the window has not taken in yet stands
/// under the command that comes before it is shown.
#[test]
fn a_step_that_comes_in_between_is_not_written_over() {
    let photo = Photo::new();
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Contrast, 3.0);
    let old = desk.app.agent.revision;
    let seen = desk.app.editor.recipe.global;
    photo.agent(|r| r.global.shadows = 7.0);
    // Not shown yet: the command has the old value of the shadows in it.
    let command = |tint: f32| C::SetAdjustments {
        adjustments: strehl_edit::Adjustments { tint, ..seen },
        region_id: None,
    };
    let ask = |desk: &mut Desk, tint: f32| {
        let (session, command) = (desk.session.clone(), command(tint));
        let request = AgentRequest {
            expected_revision: Some(old),
            author: Some("agent w".into()),
            why: None,
            command,
        };
        let reply = std::thread::spawn(move || {
            crate::agent_interface::ask_as_an_agent(&session, request).unwrap()
        });
        desk.answer(reply).error
    };
    // Taken as what it changes; or, where the window has shown the step by then, refused.
    let tint = match ask(&mut desk, 2.0) {
        None => 2.0,
        Some(said) => {
            assert!(said.contains("Workspace changed"), "{said}");
            0.0
        }
    };
    desk.until(|app| app.editor.recipe.global.shadows == 7.0);
    let now = photo.history().settings(0).unwrap().global;
    assert_eq!((now.contrast, now.shadows, now.tint), (3.0, 7.0, tint));
    // Shown, and the command says that it was written before.
    let said = ask(&mut desk, 4.0).unwrap();
    assert!(said.contains("Workspace changed"), "{said}");
    let now = photo.history().settings(0).unwrap().global;
    assert_eq!((now.shadows, now.tint), (7.0, tint));
}

#[test]
fn leaving_a_photograph_waits_for_nothing_and_loses_nothing() {
    let (photo, other) = (Photo::new(), Photo::new());
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Contrast, 3.0);
    let show = |desk: &mut Desk, path: &PathBuf| {
        desk.app.image_path = Some(path.clone());
        desk.app.result = Some(path.clone());
        let begun = Instant::now();
        desk.app.editor.open(path.clone());
        desk.longest = desk.longest.max(begun.elapsed());
    };
    let lock = held(&photo, Duration::from_secs(3));
    let to = station::DevelopIntent::Adjust(Exposure, -0.5);
    desk.app.handle_develop_intents(vec![to], 1.0);
    desk.longest = Duration::ZERO;
    show(&mut desk, &other.path);
    desk.until(|app| app.editor.loaded.is_some());
    assert!(
        !lock.is_finished(),
        "the next one is there before the last is saved"
    );
    // Back at once: the loader waits for the last edit, and no frame does; not
    // even the one that gives up the loading.
    show(&mut desk, &photo.path);
    for _ in 0..5 {
        desk.frame();
    }
    show(&mut desk, &other.path);
    show(&mut desk, &photo.path);
    desk.until(|app| app.editor.loaded.is_some());
    assert!(desk.longest < SHORT, "a frame took {:?}", desk.longest);
    lock.join().unwrap();
    assert_eq!(desk.app.editor.recipe.global.exposure, -0.5);
    let file = history::read_settings(&photo.settings).unwrap().unwrap();
    assert_eq!(file, desk.app.editor.recipe);
    assert_eq!(desk.app.editor.error, None);
    assert!(photo.dir.path().join("recovered-edits").read_dir().is_err());
}

/// The settings of a photograph that was left cannot be written: they are kept,
/// as after any save that fails.
#[test]
fn what_cannot_be_saved_after_leaving_is_kept() {
    let (photo, other) = (Photo::new(), Photo::new());
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Contrast, 3.0);
    let to = station::DevelopIntent::Adjust(Exposure, -0.5);
    desk.app.handle_develop_intents(vec![to], 1.0);
    let open = held_open(&photo.settings);
    desk.app.image_path = Some(other.path.clone());
    desk.app.result = Some(other.path.clone());
    desk.app.editor.open(other.path.clone());
    desk.until(|app| app.editor.error.is_some() && app.editor.loaded.is_some());
    drop(open);
    let error = desk.app.editor.error.clone().unwrap();
    assert!(error.contains("Saving previous photo edits"), "{error}");
    assert!(photo.dir.path().join("recovered-edits").is_dir());
    // The history has the step all the same.
    let now = photo.history().settings(0).unwrap();
    assert_eq!(now.global.exposure, -0.5);
}

/// An agent takes the last merge back and exports at once: the photograph is
/// opened again on the old linear master, the export waits until that is shown, and
/// it is the export from before the merge, byte for byte.
#[test]
fn an_export_waits_for_the_master_that_was_asked_for() {
    let photo = Photo::new();
    super::merge::merged(&photo, 9000, None);
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Exposure, -0.5);
    let folder = photo.path.parent().unwrap().to_path_buf();
    let exported = |desk: &mut Desk, name: &str| {
        let reply = desk.send(C::Export {
            file_name: name.into(),
            format: "tiff".into(),
            color_space: None,
            hdr: None,
            quality: None,
            speed: None,
            gain_map: None,
        });
        assert_eq!(desk.answer(reply).error, None);
        let file = folder.join(name);
        desk.until(|app| app.editor.exporting.is_none() && file.is_file());
        std::fs::read(&file).unwrap()
    };
    let before = exported(&mut desk, "before.tiff");
    super::merge::kept_as(&photo, "the-first");
    super::merge::merged(&photo, 30000, Some("second = 2"));
    let step = super::merge::the_bench_says_so(&photo);
    desk.until(|app| {
        let rows = app.editor.history.stand().map(|s| s.rows.len());
        rows == Some(2) && !app.editor.history.is_behind() && app.editor.loaded.is_some()
    });
    let new = exported(&mut desk, "new.tiff");
    assert!(new != before);
    let off = desk.send(C::SwitchStep { step, on: false });
    assert_eq!(desk.answer(off).error, None);
    let old = exported(&mut desk, "old.tiff");
    assert!(
        old == before,
        "the export after the undo is another picture"
    );
}

/// The master changes, the thread sees it and closes, "merged again" is written, and only
/// then does the window take a frame. It hears of a change that is older than the last
/// word in the file, and has to follow that word all the same. `late`: how long it is
/// blind. Without it the window hears first, and the word comes after.
fn the_word_comes_before_the_frame(late: Option<Duration>) {
    let photo = Photo::new();
    super::merge::merged(&photo, 9000, None);
    let mut desk = Desk::new(&photo);
    hand(&mut desk.app, &desk.ctx, Exposure, -0.5);
    desk.app.editor.flush().unwrap();
    for _ in 0..50 {
        desk.frame();
    }
    super::merge::kept_as(&photo, "the-first");
    super::merge::merged(&photo, 30000, Some("second = 2"));
    match late {
        None => desk.until(|app| app.editor.history.why_not.is_some()),
        Some(late) => std::thread::sleep(late),
    }
    super::merge::the_bench_says_so(&photo);
    desk.until(|app| {
        let history = &app.editor.history;
        history.is_open() && history.stand().is_some_and(|s| s.rows.len() == 2)
    });
}

#[test]
fn a_window_that_heard_of_the_new_master_follows_the_word_on_it() {
    the_word_comes_before_the_frame(None);
}

#[test]
fn a_window_that_was_blind_meanwhile_follows_the_word_on_a_new_master() {
    the_word_comes_before_the_frame(Some(Duration::from_secs(5)));
}

/// The same while the photograph is opened: it is read, the word is written, then a frame.
#[test]
fn a_word_on_a_new_master_that_comes_during_the_opening_is_followed() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    super::merge::worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let mut app = photo.open(&ctx);
    app.editor = Default::default();
    app.editor.history.on = true;
    app.editor.open(photo.path.clone());
    std::thread::sleep(Duration::from_secs(5));
    super::merge::the_bench_says_so(&photo);
    let end = Instant::now() + Duration::from_secs(60);
    while !app.editor.history.is_open() {
        let why = &app.editor.history.why_not;
        assert!(Instant::now() < end, "it never followed: {why:?}");
        app.poll_editing(&ctx);
        std::thread::sleep(Duration::from_millis(5));
    }
}

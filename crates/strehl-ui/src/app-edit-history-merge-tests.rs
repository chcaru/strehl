//! A photograph that was merged again in its own place (part g). No merge is run:
//! the masters are made, and so are the records beside them.
use super::review::open_on;
use super::*;
use crate::agent_interface::AgentCommand;
use sha2::Digest as _;
use strehl_edit::history::MERGE;

/// Put a master of this light in the photograph's place, as a render does, with
/// the record of a recipe beside it if `recipe` is given. As a render leaves it, the
/// linear master lies beside it: that is what the window develops.
pub(super) fn merged(photo: &Photo, light: u16, recipe: Option<&str>) {
    image::ImageBuffer::<image::Rgb<u16>, Vec<u16>>::from_fn(96, 64, |x, y| {
        image::Rgb([light + (x * 40) as u16, light + (y * 30) as u16, light])
    })
    .save(&photo.path)
    .unwrap();
    let mut linear = velvet();
    (linear.width, linear.height) = (96, 64);
    let at = |i: usize| (i / 3 % 96 * 40 + i / 3 / 96 * 30) as f32;
    linear.pixels = (0..96 * 64 * 3)
        .map(|i| (f32::from(light) + at(i)) / 65535.0)
        .collect();
    let beside = photo.path.with_file_name("master.tiff");
    strehl_edit::save_linear_tiff(&beside, &linear).unwrap();
    let Some(recipe) = recipe else { return };
    let sha = |bytes: &[u8]| -> String {
        let sum = sha2::Sha256::digest(bytes);
        sum.iter().map(|b| format!("{b:02x}")).collect()
    };
    let beside = |ending: &str| format!("{}{ending}", photo.path.display());
    let picture = sha(&std::fs::read(&photo.path).unwrap());
    let made = format!(
        "picture_sha256 = \"{picture}\"\nrecipe_sha256 = \"{}\"\n",
        sha(recipe.as_bytes())
    );
    std::fs::write(beside(".made.toml"), made).unwrap();
    std::fs::write(beside(".recipe.toml"), recipe).unwrap();
}

/// The render's record says a mark that keeps the picture from every export here.
pub(super) const MARKED: &str = "marks = [\"NOT TIMED\"]\n";

/// Whoever wants the undo keeps both files that the render would write over.
pub(super) fn kept_as(photo: &Photo, name: &str) {
    let beside = |name: &str| photo.path.with_file_name(name);
    std::fs::copy(&photo.path, beside(&format!("{name}.tiff"))).unwrap();
    std::fs::copy(
        beside("master.tiff"),
        beside(&format!("{name}-linear.tiff")),
    )
    .unwrap();
}

/// The light of the picture that the window has.
fn light(app: &StrehlApp) -> f32 {
    let loaded = app.editor.loaded.as_ref().expect("a photograph");
    loaded.image.preview(96).pixels[2]
}

/// The bench's hand, as an agent.
pub(super) fn the_bench_says_so(photo: &Photo) -> u64 {
    let mut history = photo.history();
    let by = Author::agent("bench agent");
    history.merged_again(&by, &Say::default()).unwrap().lines[0]
}

fn comes_to(app: &mut StrehlApp, ctx: &egui::Context, done: impl Fn(&StrehlApp) -> bool) {
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    while !done(app) {
        assert!(std::time::Instant::now() < until, "it never came");
        std::thread::sleep(std::time::Duration::from_millis(5));
        app.poll_editing(ctx);
    }
    quiet(app, ctx);
}

fn an_agent_exports(app: &StrehlApp) -> Result<(), String> {
    let command = AgentCommand::ExportTickedPresets {};
    let signed = app.agent_signs(&command, Some("agent g".into()), None);
    signed.map(|_| ())
}

/// A window with one edit of the person's, closed; then a new master.
pub(super) fn worked_on_and_merged(photo: &Photo, ctx: &egui::Context, recipe: Option<&str>) {
    merged(photo, 9000, None);
    let mut app = photo.open_with_history(ctx);
    hand(&mut app, ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    drop(app);
    kept_as(photo, "the-first");
    merged(photo, 30000, recipe);
}

#[test]
fn a_new_master_is_a_step_and_its_undo_brings_the_old_one_back() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let mut app = open_on(&photo, &ctx);
    let why = app.editor.history.why_not.clone().expect("another file");
    assert!(why.contains("as by a new render"), "{why}");
    an_agent_exports(&app).unwrap_err();
    // The bench says so, and the open window follows by itself.
    let step = the_bench_says_so(&photo);
    comes_to(&mut app, &ctx, |app| app.editor.history.is_open());
    an_agent_exports(&app).unwrap();
    let new = light(&app);
    let rows = &app.editor.history.stand().unwrap().rows;
    let last = rows.last().unwrap().clone();
    assert_eq!((last.n, last.merge, last.in_merge), (step, true, false));
    assert_eq!(rows.len(), 2, "one step more, and the person's stands");
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    // Off: the picture of the old master, with the same settings on it.
    app.editor.switch_step(&last);
    comes_to(&mut app, &ctx, |app| {
        app.editor.loaded.is_some() && light(app) < new
    });
    let said = app.editor.history.stand().unwrap().of_the_picture.clone();
    assert!(said.unwrap().contains("the-first-linear.tiff"));
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    an_agent_exports(&app).unwrap();
    // And on again.
    let off = app
        .editor
        .history
        .stand()
        .unwrap()
        .rows
        .last()
        .unwrap()
        .clone();
    assert!(!off.on);
    app.editor.switch_step(&off);
    comes_to(&mut app, &ctx, |app| {
        app.editor.loaded.is_some() && light(app) == new
    });
    assert_eq!(app.editor.history.stand().unwrap().of_the_picture, None);
}

#[test]
fn an_undo_says_plainly_that_the_old_master_is_gone() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    // The old photograph is there still. It is not what the window developed.
    std::fs::remove_file(photo.path.with_file_name("the-first-linear.tiff")).unwrap();
    the_bench_says_so(&photo);
    let mut app = photo.open_with_history(&ctx);
    let new = light(&app);
    let merge = app
        .editor
        .history
        .stand()
        .unwrap()
        .rows
        .last()
        .unwrap()
        .clone();
    app.editor.switch_step(&merge);
    quiet(&mut app, &ctx);
    quiet(&mut app, &ctx);
    let stand = app.editor.history.stand().unwrap();
    assert!(!stand.rows.last().unwrap().on);
    let said = stand.of_the_picture.clone().unwrap();
    assert!(said.contains("is not in the folder any more"), "{said}");
    assert_eq!(light(&app), new);
    let refused = an_agent_exports(&app).unwrap_err();
    assert!(
        refused.contains("the master before it is gone"),
        "{refused}"
    );
}

/// The person says it by the button when the bench has said it already, and the window has
/// not heard that yet. They are right: no refusal, and no second step.
#[test]
fn the_person_says_what_the_bench_has_said_already() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let mut app = open_on(&photo, &ctx);
    assert!(app.editor.history.may_belong());
    let step = the_bench_says_so(&photo);
    app.editor.belongs_here();
    // Whatever comes first: never again as another file.
    comes_to(&mut app, &ctx, |app| {
        app.editor.history.is_open() || app.editor.history.why_not.is_some()
    });
    assert_eq!(app.editor.history.why_not, None);
    let rows = &app.editor.history.stand().unwrap().rows;
    let merges: Vec<u64> = rows.iter().filter(|r| r.merge).map(|r| r.n).collect();
    assert_eq!(merges, [step]);
}

/// Without a record nobody but the person can say it: by the button.
#[test]
fn the_person_says_by_a_button_that_it_is_the_same_photograph() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, None);
    let by = Author::agent("bench agent");
    let refused = photo.history().merged_again(&by, &Say::default());
    refused.expect_err("no record names this picture");
    let mut app = open_on(&photo, &ctx);
    assert!(app.editor.history.may_belong());
    let frame = |app: &mut StrehlApp, events: Vec<egui::Event>| {
        let input = egui::RawInput {
            screen_rect: Some(egui::Rect::from_min_size(
                egui::Pos2::ZERO,
                egui::vec2(420.0, 600.0),
            )),
            events,
            ..Default::default()
        };
        let out = ctx.run(input, |ctx| {
            egui::CentralPanel::default().show(ctx, |ui| app.develop_history_notes(ui));
        });
        out.shapes.iter().find_map(|shape| match &shape.shape {
            egui::Shape::Text(text) if text.galley.job.text.contains("SAME PHOTOGRAPH") => {
                Some(text.pos + text.galley.size() * 0.5)
            }
            _ => None,
        })
    };
    let at = frame(&mut app, Vec::new()).expect("the button");
    let press = |pressed| egui::Event::PointerButton {
        pos: at,
        button: egui::PointerButton::Primary,
        pressed,
        modifiers: Default::default(),
    };
    frame(&mut app, vec![egui::Event::PointerMoved(at)]);
    frame(&mut app, vec![press(true)]);
    frame(&mut app, vec![press(false)]);
    comes_to(&mut app, &ctx, |app| app.editor.history.is_open());
    let history = photo.history();
    let last = history.lines().iter().rfind(|l| l.act == "step").unwrap();
    assert_eq!(
        (last.kind.as_str(), last.by.name.as_str()),
        (MERGE, "the person")
    );
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    an_agent_exports(&app).unwrap();
}

/// The master is changed and the step written while the window has it open.
#[test]
fn an_open_window_takes_in_the_new_master() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    merged(&photo, 9000, None);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    let old = light(&app);
    merged(&photo, 30000, Some("second = 2"));
    the_bench_says_so(&photo);
    comes_to(&mut app, &ctx, |app| {
        app.editor.loaded.is_some() && light(app) > old
    });
    assert_eq!(app.editor.recipe.global.exposure, -0.5);
    assert_eq!(app.editor.error, None);
}

/// The second merge was marked and the third was not. Back on the second, its mark
/// counts, though the record beside the photograph is the third's.
#[test]
fn an_earlier_master_keeps_its_mark() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    worked_on_and_merged(&photo, &ctx, Some("second = 2"));
    let record = format!("{}.made.toml", photo.path.display());
    let marked = std::fs::read_to_string(&record).unwrap() + MARKED;
    std::fs::write(&record, marked).unwrap();
    the_bench_says_so(&photo);
    let mut app = photo.open_with_history(&ctx);
    app.editor.refuse_without_marks().unwrap_err();
    drop(app);
    kept_as(&photo, "the-second");
    merged(&photo, 50000, Some("third = 3"));
    the_bench_says_so(&photo);
    app = photo.open_with_history(&ctx);
    app.editor.refuse_without_marks().unwrap();
    let newest = light(&app);
    let last = app
        .editor
        .history
        .stand()
        .unwrap()
        .rows
        .last()
        .unwrap()
        .clone();
    app.editor.switch_step(&last);
    comes_to(&mut app, &ctx, |app| {
        app.editor.loaded.is_some() && light(app) < newest
    });
    let refused = app.editor.refuse_without_marks().unwrap_err().to_string();
    assert!(
        refused.contains("the-second-linear.tiff, which is marked NOT TIMED"),
        "{refused}"
    );
}

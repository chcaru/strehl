//! What the window says and does where a history cannot be used, or a word about layers does not reach the photograph (R7
//! and R8 of the fifth reading), and Relief that is measured on the subject alone.
use super::*;
pub(super) use crate::app::develop_history::SHUT_OUT;
use station::AdjustmentField::Exposure;
use strehl_edit::history::NewLayer;
use strehl_edit::{LayerPixels, LayerPlace};

const SIZE: [u32; 2] = [96, 64];

/// One frame of what the history has to say. Gives the words, and where `label` lies.
pub(super) fn notes(
    app: &mut StrehlApp,
    ctx: &egui::Context,
    events: Vec<egui::Event>,
    label: &str,
) -> (String, Option<egui::Pos2>) {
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
    let (mut said, mut at) = (String::new(), None);
    for shape in &out.shapes {
        if let egui::Shape::Text(text) = &shape.shape {
            let words = &text.galley.job.text;
            if words.eq_ignore_ascii_case(label) {
                at = Some(text.pos + text.galley.size() * 0.5);
            }
            said.push_str(words);
            said.push('\n');
        }
    }
    (said, at)
}

pub(super) fn press(app: &mut StrehlApp, ctx: &egui::Context, label: &str) {
    let (said, at) = notes(app, ctx, Vec::new(), label);
    let at = at.unwrap_or_else(|| panic!("no button {label} in {said}"));
    let button = |pressed| egui::Event::PointerButton {
        pos: at,
        button: egui::PointerButton::Primary,
        pressed,
        modifiers: Default::default(),
    };
    notes(app, ctx, vec![egui::Event::PointerMoved(at)], label);
    notes(app, ctx, vec![button(true)], label);
    notes(app, ctx, vec![button(false)], label);
}

/// One line is spoilt, and no second copy has it.
fn spoil(photo: &Photo, line: usize) {
    std::fs::remove_file(history::history_spare_path(&photo.settings)).unwrap();
    spoil_a_line(photo, line);
}

pub(super) fn spoil_a_line(photo: &Photo, line: usize) {
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let mut lines: Vec<&str> = text.lines().collect();
    lines[line] = "{\"n\":spoilt";
    std::fs::write(photo.history_file(), lines.join("\n") + "\n").unwrap();
}

pub(super) fn open_closed(photo: &Photo, ctx: &egui::Context) -> StrehlApp {
    let mut app = photo.open(ctx);
    app.editor = Default::default();
    app.editor.history.on = true;
    app.editor.recovery_root = Some(photo.dir.path().join("recovered-edits"));
    app.editor.open(photo.path.clone());
    settle(&mut app, ctx);
    assert!(!app.editor.history.is_open());
    app
}

/// The person's button: the damaged line goes, the rest of the history is there again, the
/// picture stands as it stood, with what was edited meanwhile.
#[test]
fn a_damaged_line_is_shut_out_by_a_button_and_the_rest_goes_on() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    hand(&mut app, &ctx, station::AdjustmentField::Contrast, 5.0);
    hand(&mut app, &ctx, station::AdjustmentField::Shadows, 9.0);
    app.editor.flush().unwrap();
    drop(app);
    let line = photo
        .history()
        .lines()
        .iter()
        .filter(|l| l.act == "step")
        .nth(1)
        .unwrap()
        .n;
    spoil(&photo, line as usize);
    let spoilt = std::fs::read(photo.history_file()).unwrap();
    let mut app = open_closed(&photo, &ctx);
    move_slider(&mut app, &ctx, 1.0);
    app.editor.flush().unwrap();
    let (said, _) = notes(&mut app, &ctx, Vec::new(), "");
    assert!(said.contains("cannot be read whole"), "{said}");
    assert_eq!(std::fs::read(photo.history_file()).unwrap(), spoilt);
    press(&mut app, &ctx, SHUT_OUT);
    settle(&mut app, &ctx);
    assert!(
        app.editor.history.is_open(),
        "{:?}",
        app.editor.history.why_not
    );
    let now = &app.editor.recipe.global;
    assert_eq!((now.exposure, now.contrast, now.shadows), (1.0, 5.0, 9.0));
    let (said, at) = notes(&mut app, &ctx, Vec::new(), SHUT_OUT);
    assert!(at.is_none() && said.contains("is shut out"), "{said}");
    assert!(said.contains(".damaged-"), "the kept file is named: {said}");
    let kept = photo.beside();
    let kept = kept.iter().find(|n| n.contains(".damaged-")).unwrap();
    let kept = photo.settings.with_file_name(kept);
    assert_eq!(std::fs::read(kept).unwrap(), spoilt);
    // The other steps have their switches, and work goes on.
    let steps = app.editor.history.stand().unwrap().rows.len();
    assert!(steps >= 2, "{steps}");
    hand(&mut app, &ctx, Exposure, -1.0);
    assert_eq!(photo.history().settings(0).unwrap().global.exposure, -1.0);
}

/// The line is spoilt while the window has it open; and a line of a newer Strehl has no
/// such button.
#[test]
fn an_open_window_offers_it_too_and_never_for_a_newer_strehls_line() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    spoil(&photo, 1);
    hand(&mut app, &ctx, Exposure, -0.7);
    assert!(!app.editor.history.is_open());
    assert!(
        notes(&mut app, &ctx, Vec::new(), SHUT_OUT).1.is_some(),
        "{:?}",
        app.editor.history.why_not
    );
    drop(app);
    let photo = Photo::new();
    photo.agent(|r| r.global.tint = 9.0);
    let text = std::fs::read_to_string(photo.history_file()).unwrap();
    let newer = text.replacen("\"do\":\"step\"", "\"do\":\"step\",\"needs\":99", 1);
    std::fs::write(photo.history_file(), newer).unwrap();
    let mut app = open_closed(&photo, &ctx);
    let (said, at) = notes(&mut app, &ctx, Vec::new(), SHUT_OUT);
    assert!(at.is_none() && said.contains("newer Strehl"), "{said}");
}

fn lay(photo: &Photo) {
    let file = photo.dir.path().join("layer");
    let at = |x: u32, y: u32| ([0.8; 3], if x < 24 && y < 24 { 1.0 } else { 0.0 });
    std::fs::write(
        &file,
        LayerPixels::encode(SIZE, LayerPlace::After, at).unwrap(),
    )
    .unwrap();
    let new = NewLayer {
        file,
        strength: 1.0,
        marks: vec!["drawn".into()],
        ..NewLayer::default()
    };
    let by = Author::agent("bench agent");
    let mut history = photo.history();
    history.layer(&by, &new, &Say::default()).unwrap();
}

/// R8: the history was damaged after a layer was laid. No moment brings the layer into this
/// window, so it does not say "in a moment": it says what does.
#[test]
fn a_layer_that_never_comes_is_not_promised() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let folder = photo.settings.parent().unwrap().to_owned();
    strehl_edit::allow_layers(&folder, true).unwrap();
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    app.editor.flush().unwrap();
    // Laid and spoilt before the window looks again.
    lay(&photo);
    spoil(&photo, 1);
    let until = std::time::Instant::now() + std::time::Duration::from_secs(60);
    while app.editor.history.is_open() {
        assert!(std::time::Instant::now() < until, "it never looked");
        std::thread::sleep(std::time::Duration::from_millis(5));
        app.poll_editing(&ctx);
    }
    let why = app.editor.lacks_a_layer_on_disk().expect("it is not shown");
    assert!(!why.contains("in a moment"), "{why}");
    assert!(why.contains("Open the photograph again"), "{why}");
    assert!(why.contains("shut out the damaged line"), "{why}");
    // And that is true.
    press(&mut app, &ctx, SHUT_OUT);
    settle(&mut app, &ctx);
    assert_eq!(app.editor.recipe.layers.len(), 1);
    assert_eq!(app.editor.lacks_a_layer_on_disk(), None);
}

/// What the list in memory holds is out of reach while a history is open, so it lights no
/// button; once the history is closed it is the undo again.
#[test]
fn an_old_list_lights_no_undo_while_a_history_is_open() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let mut on = photo.open_with_history(&ctx);
    let recipe = on.editor.recipe.clone();
    on.editor.undo_of_before(recipe);
    assert!(on.editor.history.is_open() && on.editor.history_depths().0 == 1);
    assert!(!on.editor.can_undo(), "nothing would come of it");
    assert!(!on.editor.can_redo());
    hand(&mut on, &ctx, Exposure, -0.5);
    assert!(on.editor.can_undo());
}

/// R7: a folder nearer to the photograph has another word, and that one counts.
#[test]
fn a_nearer_word_is_named_where_the_librarys_does_not_reach() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let folder = photo.settings.parent().unwrap().to_owned();
    let mut app = photo.open_with_history(&ctx);
    app.editor.history.library = folder.parent().map(Into::into);
    strehl_edit::allow_layers(&folder, false).unwrap();
    let why = app.editor.allow_layers(true).unwrap_err().to_string();
    assert!(why.contains("says no, and counts before it"), "{why}");
    let name = folder.file_name().unwrap().to_string_lossy().into_owned();
    assert!(why.contains(&name), "the folder is named: {why}");
    assert_eq!(app.editor.history.layers_allowed, Some(false));
    std::fs::remove_file(folder.join(strehl_edit::LIBRARY_KEEPS)).unwrap();
    app.editor.allow_layers(true).unwrap();
    assert_eq!(app.editor.history.layers_allowed, Some(true));
    app.editor.allow_layers(false).unwrap();
}

/// Relief set in a window with a history is measured on the subject alone. The file beside
/// the photograph says so, and no later edit or save loses it. A window without a history
/// writes what it wrote.
#[test]
fn relief_from_here_is_measured_on_the_subject_and_its_file_says_so() {
    let (photo, ctx) = (Photo::new(), egui::Context::default());
    let relief = || std::fs::read_to_string(strehl_edit::relief_path(&photo.settings));
    let set = |app: &mut StrehlApp, to: f32| {
        app.handle_develop_intents(vec![station::DevelopIntent::SetRelief(to)], 1.0);
        app.editor.commit_edit();
        quiet(app, &ctx);
        app.editor.flush().unwrap();
    };
    let mut app = photo.open(&ctx);
    set(&mut app, 0.4);
    assert!(!relief().unwrap().contains("bare"));
    drop(app);
    let mut app = photo.open_with_history(&ctx);
    hand(&mut app, &ctx, Exposure, -0.5);
    assert!(!app.editor.recipe.relief_bare, "an old one stays as it was");
    set(&mut app, 0.6);
    assert!(app.editor.recipe.relief_bare);
    hand(&mut app, &ctx, Exposure, -0.7);
    app.editor.flush().unwrap();
    assert!(relief().unwrap().contains("\"bare\": true"));
    drop(app);
    // Without the history the file alone says it, and an edit there keeps it.
    let mut app = photo.open(&ctx);
    assert!(app.editor.recipe.relief_bare);
    set(&mut app, 0.7);
    assert!(relief().unwrap().contains("\"bare\": true"));
    // So does an agent that sends all settings: what goes over the wire never has it.
    app.result_viewer.source_size = SIZE;
    let mut wire = app.editor.recipe.clone();
    (wire.relief, wire.relief_bare, wire.global.tint) = (0.0, false, 2.0);
    app.apply_agent_command(crate::agent_interface::AgentCommand::SetDevelop { recipe: wire })
        .unwrap();
    quiet(&mut app, &ctx);
    app.editor.flush().unwrap();
    assert_eq!(app.editor.recipe.global.tint, 2.0);
    assert!(relief().unwrap().contains("\"bare\": true"));
    set(&mut app, 0.0);
    assert!(relief().is_err());

    // A save that comes before the window was shown it has it too, also where only the
    // way of measuring is another: off and on again at the same strength.
    drop(app);
    let mut app = photo.open(&ctx);
    set(&mut app, 0.5);
    drop(app);
    assert!(!relief().unwrap().contains("bare"));
    let mut app = photo.open_with_history(&ctx);
    for to in [0.0, 0.5] {
        app.handle_develop_intents(vec![station::DevelopIntent::SetRelief(to)], 1.0);
        app.editor.commit_edit();
    }
    app.editor.flush().unwrap();
    assert!(relief().unwrap().contains("\"bare\": true"));
}

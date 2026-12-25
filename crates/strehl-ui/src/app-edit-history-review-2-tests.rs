//! What the second review found (its probes `g1` to `g13`, in
//! `experiments/agent-toolbox-build/p2b/review/window-probes-2.rs`).
use super::merge::{the_bench_says_so, worked_on_and_merged};
use super::*;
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

fn person() -> Author {
    Author::person("the person")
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

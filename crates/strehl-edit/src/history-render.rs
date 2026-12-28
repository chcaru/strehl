//! A new render of the same frames in a place of its own: the history goes along, as the
//! settings do. What the person holds, and how far an agent may go, binds there too.
//!
//! - Every line is copied, and one says that it goes on for the new picture.
//! - The layers are off: each is light over the picture that it was made for. They stay in
//!   the list, with their pixels, and the person may switch one on.
//! - The settings are those that the render was asked for with. What was changed while it
//!   ran is taken back by one step of Strehl's, in the new place only.
//!
//! A layer whose pixels do not come, for the disk is full, stops nothing: the history says for
//! good which came and which did not. One that cannot be read whole does not go along. The new
//! place then begins one of its own, and says so for as long as it is there.
use super::*;

/// How Strehl signs what it does for a new render.
const NEW_RENDER: &str = "a new render";
/// What such a history begins to say of the one that did not come along.
pub(super) const NOT_ALONG: &str = "the history of the picture that this render was asked from";

/// The history beside the settings file `from` goes on beside `to`, where a new render has
/// just come: its picture and its settings lie there already. Where there is none, there is
/// nothing to do.
pub fn history_for_a_new_render(from: &Path, to: &Path) -> Result<()> {
    let mut settings = read_settings(to)?.unwrap_or_default();
    let mut layers = Vec::new();
    let mut files = Vec::new();
    let along = match History::open(from) {
        Ok(None) => return Ok(()),
        Ok(Some(history)) => {
            for line in history.lines() {
                files.extend(line.files.iter().map(|f| f.sha256.clone()));
                if line.kind == LAYER {
                    layers.push(format!("\u{201c}{}\u{201d} (step {})", line.name, line.n));
                }
            }
            history.rendered_to(to, &settings)
        }
        Err(why) => Err(why),
    };
    let Err(why) = along else { return Ok(()) };
    ensure!(
        !why.is::<HasOne>(),
        "{} has a history of its own",
        to.display()
    );
    // Half of one, if anything: the folder is the new render's own.
    for half in [history_path(to), history_spare_path(to)] {
        let _ = std::fs::remove_file(half);
    }
    let folder = history_files_path(to);
    for file in files {
        let _ = std::fs::remove_file(folder.join(file));
    }
    let _ = std::fs::remove_dir(folder); // if nothing else lies there
    settings.layers.clear();
    let settings = settings.numbered();
    let none = match layers.is_empty() {
        true => String::new(),
        false => format!("None of its layers came along: {}. ", layers.join(", ")),
    };
    let said = format!(
        "{NOT_ALONG} did not come along, so what you held there and how far agents may go does not \
         count here: say it again. {none}The old picture keeps its history. Why: {why:#}"
    );
    History::begin_as(to, &settings, false, &said)?;
    Ok(())
}

/// There is a history already.
#[derive(Debug)]
struct HasOne;

impl std::error::Error for HasOne {}

impl std::fmt::Display for HasOne {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("there is a history")
    }
}

impl History {
    fn rendered_to(&self, to: &Path, settings: &DevelopmentRecipe) -> Result<()> {
        if history_path(to).exists() {
            return Err(HasOne.into());
        }
        let by = Author::strehl(NEW_RENDER);
        let mut copy = self.copy_to(&by, to, "a new render of the same frames")?;
        copy.add(|h| {
            let on = h.steps_on(0);
            let layers = on.into_iter().filter_map(|n| h.line(n).ok());
            let layers: Vec<u64> = layers.filter(|l| l.kind == LAYER).map(|l| l.n).collect();
            let lines = match layers.is_empty() {
                true => Vec::new(),
                false => {
                    let mut line = Line::new(&by, "undo");
                    line.of = layers;
                    line.why = "a layer is light over the picture that it was made for".into();
                    vec![line]
                }
            };
            Ok((lines, Ok(Done::default())))
        })?;
        let mut asked = settings.clone();
        asked.layers = Vec::new();
        let say = Say {
            name: "the settings that this render was asked for with".into(),
            ..Say::default()
        };
        copy.step(&by, &asked.numbered(), &say)?;
        copy.saved()
    }

    /// The line from which on this is the history of a new render's picture.
    pub(super) fn new_render_from(&self) -> Option<u64> {
        let by = Author::strehl(NEW_RENDER);
        let mut lines = self.lines.iter().rev();
        lines
            .find(|l| l.is("photograph") && l.by == by)
            .map(|l| l.n)
    }
}

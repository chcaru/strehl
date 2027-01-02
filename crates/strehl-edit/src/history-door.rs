//! One question to a history and its answer, as JSON: the door of the
//! `strehl-history` program, and of whatever else is not written in Rust.
use super::settings::all_settings;
use super::{
    Author, Done, Frozen, GIVE_BOTH, Hand, History, LookAgain, NewLayer, Other, Place, Reads,
    Refusal, Say, Take, history_is_gone, owed_by_passes, settings_from,
};
use crate::{DevelopmentRecipe, GroundSpotsFile, KeyAreasFile, PlateFile, ReliefFile};
use anyhow::{Context, Result, bail, ensure};
use serde::Deserialize;
use serde_json::{Value, json};
use std::path::{Path, PathBuf};

#[derive(Debug, Default, Deserialize)]
#[serde(default, deny_unknown_fields)]
struct Ask {
    call: String,
    /// The photograph's settings file, there or not: the history lies beside it.
    edits: PathBuf,
    by: Option<Author>,
    /// What a history begins with, when there is no settings file.
    begin: Option<Value>,
    settings: Option<Value>,
    name: String,
    why: String,
    on: u64,
    /// The last line that the asker saw, and the `check` that came with it.
    seen: Option<u64>,
    seen_check: String,
    /// The line after which the settings stood that a step was made from.
    from: Option<u64>,
    from_check: String,
    group: Option<u64>,
    took: Option<u64>,
    kind: String,
    what: Value,
    marks: Vec<String>,
    place: Option<Place>,
    files: Vec<PathBuf>,
    /// `layer`: the file that its pixels lie in, and how much of it shows.
    file: PathBuf,
    strength: Option<f32>,
    /// `layer`: what of the photograph it was reckoned from, and the pictures of
    /// other captures whose light is in it, each with its name.
    reads: Reads,
    passes: Vec<(String, PathBuf)>,
    /// `layer`: what the layers of those pictures owe already.
    owed: Vec<String>,
    number: Option<u64>,
    steps: Vec<u64>,
    step_name: Option<String>,
    author: Option<String>,
    since: Option<String>,
    only: String,
}

/// The settings beside a photograph, read strictly: the settings file and the
/// four files that lie with it. `None` when there is no settings file.
pub fn read_settings(edits: &Path) -> Result<Option<DevelopmentRecipe>> {
    fn beside<T: serde::de::DeserializeOwned>(path: &Path) -> Result<Option<T>> {
        match std::fs::read(path) {
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
            bytes => serde_json::from_slice(&bytes?)
                .with_context(|| format!("reading {}", path.display()))
                .map(Some),
        }
    }
    let Some(mut recipe) = beside::<DevelopmentRecipe>(edits)? else {
        return Ok(None);
    };
    if let Some(file) = beside::<GroundSpotsFile>(&crate::ground_spots_path(edits))? {
        file.validate()?;
        recipe.ground_spots = file.ground_spots;
    }
    if let Some(file) = beside::<ReliefFile>(&crate::relief_path(edits))? {
        file.validate()?;
        file.give(&mut recipe);
    }
    if let Some(file) = beside::<PlateFile>(&crate::plate_path(edits))? {
        file.validate()?;
        recipe.plate = file.plate;
    }
    if let Some(file) = beside::<KeyAreasFile>(&crate::key_areas_path(edits))? {
        file.validate()?;
        file.give(&mut recipe);
    }
    recipe
        .validate()
        .with_context(|| format!("the settings in {}", edits.display()))?;
    Ok(Some(recipe))
}

/// Why something was refused, and where the held place lies that is in the way:
/// its box in fractions of the file as it lies. `look_again`: the history is not
/// the one that the asker saw.
pub fn history_refusal(error: &anyhow::Error) -> Value {
    let mut said = json!({ "refused": format!("{error:#}") });
    let hold = error.downcast_ref::<Refusal>().and_then(|r| r.hold);
    if let Some((line, held)) = hold {
        said["hold"] = json!(line);
        said["box"] = json!(held);
    }
    if error.is::<LookAgain>() {
        said["look_again"] = true.into();
    }
    said
}

/// Every question that a history answers.
const QUESTIONS: [&str; 18] = [
    "begin",
    "belongs",
    "branch",
    "hold",
    "keep",
    "layer",
    "let go",
    "limit",
    "merged again",
    "record",
    "redo",
    "report",
    "settings",
    "shut out",
    "step",
    "try",
    "undo",
    "version",
];

/// What `strehl-history` can be asked, as JSON. Who finds the program beside
/// an older or a newer one asks this first.
pub fn history_serves() -> Value {
    json!({
        "serves": 1,
        "program": "strehl-history",
        "version": env!("CARGO_PKG_VERSION"),
        "build": option_env!("STREHL_BUILD_ID").unwrap_or("unknown"),
        "commit": option_env!("STREHL_BUILD_COMMIT").unwrap_or("unknown"),
        "questions": QUESTIONS,
    })
}

/// The answer where there is no history, and nobody asked for one to begin.
pub(super) fn no_history(edits: &Path, as_before: bool) -> Value {
    let mut said = json!({"none": true});
    if let Some(gone) = history_is_gone(edits).filter(|_| !as_before) {
        said["noticed"] = json!([gone]);
    }
    said
}

/// Answer one question. `person` says that a person asks: without it nobody
/// signs as one.
pub fn history_answer(ask: &Value, person: bool) -> Result<Value> {
    let mut begun = None;
    let answer = answered(ask, person, &mut begun);
    if let (Err(_), Some(edits)) = (&answer, begun) {
        // Nothing was changed, so no history is begun by it either.
        let _ = History::take_back_a_beginning(&edits);
    }
    answer
}

fn answered(ask: &Value, person: bool, begun: &mut Option<PathBuf>) -> Result<Value> {
    let ask: Ask = serde_json::from_value(ask.clone()).context("the question")?;
    ensure!(
        !ask.edits.as_os_str().is_empty(),
        "say which photograph, with edits"
    );
    let by = match &ask.by {
        Some(by) => by.clone(),
        None if person => Author::person("the person"),
        None => Author::agent(""),
    };
    ensure!(
        by.kind != Hand::Program,
        "nobody signs as Strehl itself from here"
    );
    ensure!(
        (by.kind == Hand::Person) == person,
        "a person's step is signed with --person, and nothing else is"
    );
    // Before anything is opened or begun: a number goes with its check, and an
    // agent's step has both.
    let both = |n: Option<u64>, check: &str| n.is_some() != check.is_empty();
    let step = !person && matches!(ask.call.as_str(), "step" | "record" | "layer");
    // Settings with a layer are refused by every desktop where the history is off.
    let switched_on = std::env::var("STREHL_EDIT_HISTORY").is_ok_and(|v| v == "on");
    ensure!(
        !matches!(ask.call.as_str(), "layer" | "may lay") || switched_on,
        "A layer needs the history that is still behind a setting: STREHL_EDIT_HISTORY=on, here and \
         where the desktop is started. Nothing was changed"
    );
    let mut owed = Vec::new();
    let mut asked_the_library = None;
    // Asked before a layer is taken off for a new one in its place: neither that one nor
    // the old one would come back where the library has no word for it.
    let only_asks = ask.call == "may lay";
    if ask.call == "layer" || only_asks {
        owed = owed_by_passes(&ask.passes)?;
        let more = ask.owed.iter().filter(|w| !owed.contains(w));
        let more: Vec<String> = more.cloned().collect();
        owed.extend(more);
        let needs = match owed.is_empty() {
            true => crate::SETTINGS_WITH_LAYERS,
            false => crate::SETTINGS_WITH_DEBTS,
        };
        let store = std::env::var_os("BENCH_STORE").map(PathBuf::from);
        let ask_of = ask.edits.clone();
        let may = move |stands: u32| {
            crate::refuse_unless_kept(&ask_of, store.as_deref(), needs.max(stands))
        };
        may(0)?;
        asked_the_library = Some(may);
    }
    ensure!(
        both(ask.seen, &ask.seen_check)
            && both(ask.from, &ask.from_check)
            && !(step && ask.seen.or(ask.from).is_none()),
        "{GIVE_BOTH}"
    );
    let on_disk = read_settings(&ask.edits)?;
    let mut history = match History::open(&ask.edits)? {
        Some(history) => history,
        // A look begins nothing.
        None if matches!(ask.call.as_str(), "report" | "settings") => {
            return Ok(no_history(&ask.edits, !switched_on));
        }
        None => {
            let begin = match (&on_disk, &ask.begin) {
                (Some(recipe), _) => recipe.clone(),
                (None, Some(begin)) => settings_from(begin)?,
                (None, None) => DevelopmentRecipe::default(),
            };
            *begun = Some(ask.edits.clone());
            History::begin_as(&ask.edits, &begin, !switched_on, "")?
        }
    };
    history.as_before = !switched_on;
    // What another Strehl changed meanwhile comes first.
    let found = match &on_disk {
        Some(recipe) if history.read_only().is_none() => {
            history.found_by(|| Ok(read_settings(&ask.edits)?.unwrap_or_else(|| recipe.clone())))?
        }
        _ => None,
    };
    // That look may have found that this library loses layers.
    if let Some(may) = asked_the_library {
        may(match only_asks {
            true => history.settings(ask.on)?.version,
            false => 0,
        })?;
    }
    if only_asks {
        return Ok(json!({"may": true}));
    }
    let say = Say {
        name: ask.name.clone(),
        why: ask.why.clone(),
        on: ask.on,
        seen: ask.seen,
        seen_check: ask.seen_check.clone(),
        from: ask.from,
        from_check: ask.from_check.clone(),
        shown: None,
        group: ask.group,
        took: ask.took,
    };
    let other = |history: &History| -> Result<Other> {
        Ok(Other {
            kind: ask.kind.clone(),
            what: ask.what.clone(),
            marks: ask.marks.clone(),
            reaches: ask.place.clone(),
            files: ask
                .files
                .iter()
                .map(|f| history.freeze(f))
                .collect::<Result<Vec<Frozen>>>()?,
        })
    };
    let take = Take {
        number: ask.number,
        name: ask.step_name.clone(),
        author: ask.author.clone(),
        since: ask.since.clone(),
        why: ask.why.clone(),
        on: ask.on,
        seen: ask.seen,
        seen_check: ask.seen_check.clone(),
    };
    // Whoever only looks is shown what is there; everybody else goes on from
    // what they saw. The model asks again under its lock.
    let looks = ["report", "settings", "version", "belongs"].contains(&ask.call.as_str());
    let seen = match history.read_only() {
        None if !looks => {
            // Also what a version or an undo is meant for: the settings that
            // the asker was handed last.
            history.saw(ask.from, &ask.from_check)?;
            let seen = history.saw(ask.seen, &ask.seen_check)?;
            ensure!(!step || ask.seen.is_some(), "{GIVE_BOTH}");
            seen
        }
        _ => history.last(),
    };
    let done: Done = match ask.call.as_str() {
        // As far as the file can be read: `read_only` says whether that is all.
        "settings" => {
            return Ok(json!({
                "settings": all_settings(&history.settings(ask.on)?)?, "last": history.last(),
                "check": history.check(history.last()), "found": found, "read_only": history.read_only(), "noticed": history.noticed(),
            }));
        }
        "begin" => Done {
            same: true,
            unseen: history.others(&by, ask.on, seen),
            ..Done::default()
        },
        "report" => {
            let mut report = history.report(ask.on)?;
            report["found"] = json!(found);
            report["picture"] = json!(history.master_in_words());
            return Ok(report);
        }
        "version" => {
            let settings = all_settings(&history.version(&ask.name)?)?;
            return Ok(json!({
                "settings": settings, "last": history.last(),
                "check": history.check(history.last()), "found": found, "new_here": history.new_here(), "noticed": history.noticed(),
            }));
        }
        "step" => {
            let settings = ask.settings.as_ref().context("a step needs its settings")?;
            history.step(&by, &settings_from(settings)?, &say)?
        }
        "record" => {
            let other = other(&history)?;
            history.record(&by, &other, &say)?
        }
        "layer" => {
            let new = NewLayer {
                file: ask.file.clone(),
                strength: ask.strength.unwrap_or(1.0),
                marks: ask.marks.clone(),
                what: ask.what.clone(),
                owed,
                reads: ask.reads,
            };
            history.layer(&by, &new, &say)?
        }
        "try" => {
            let other = other(&history)?;
            history.tried(&by, &other, &say)?
        }
        "undo" => history.undo(&by, &take)?,
        "redo" => history.redo(&by, ask.on)?,
        "keep" => history.keep(&by, &ask.name, &say)?,
        "branch" => history.branch(&by, &ask.name)?.1,
        "hold" => history.hold(&by, ask.place.clone(), &ask.steps, &say)?,
        "let go" => history.let_go(&by, &say)?,
        "belongs" => history.belongs(&by, &ask.why)?,
        "merged again" => history.merged_again(&by, &say)?,
        // The file with all of it is kept beside it: `kept_as` names it.
        "shut out" => {
            let shut = history.shut_out(&by, || read_settings(&ask.edits))?;
            return Ok(json!({
                "shut_out": shut, "last": history.last(), "check": history.check(history.last()),
                "read_only": history.read_only(), "noticed": history.noticed(),
                "settings": all_settings(&history.settings(ask.on)?)?,
            }));
        }
        "limit" => history.limit(&by, &ask.only, ask.place.clone(), &say)?,
        other => bail!("no question is called \u{201c}{other}\u{201d}"),
    };
    let on = match ask.call.as_str() {
        "branch" => done.lines[0],
        _ => ask.on,
    };
    let (offered, beyond) = history.offered(on)?;
    let unseen = done.unseen.iter().filter_map(|n| history.line(*n).ok());
    let unseen: Vec<String> = unseen
        .map(|l| format!("line {}, {}: {}", l.n, l.by.words(), l.words()))
        .collect();
    Ok(json!({
        "done": done,
        "unseen": unseen,
        "last": history.last(),
        "check": history.check(history.last()),
        "found": found,
        "read_only": history.read_only(),
        "noticed": history.noticed(),
        "settings": all_settings(&history.settings(on)?)?,
        "offered": all_settings(&offered)?,
        "beyond": beyond,
        "picture": history.master_in_words(),
        "out_of_date": history.layers_out_of_date(on),
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The list that other programs read and the arms that answer are one.
    #[test]
    fn what_it_says_it_serves_is_what_it_answers() {
        let source = include_str!("history-door.rs").replace("\r\n", "\n");
        let (_, arms) = source.split_once("fn answered(").unwrap();
        let (arms, _) = arms.split_once("other => bail!").unwrap();
        let mut answered: Vec<&str> = arms
            .lines()
            .filter_map(|l| l.strip_prefix("        \"")?.split_once("\" => "))
            .map(|(name, _)| name)
            .filter(|name| !name.contains('"'))
            .collect();
        answered.sort_unstable();
        answered.dedup();
        assert_eq!(answered, QUESTIONS);
        assert_eq!(history_serves()["questions"], json!(QUESTIONS));
    }
}

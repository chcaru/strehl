//! May a layer be laid in this library? (P2 part c, the fourth and fifth rounds.)
//!
//! A desktop of before the stop for a newer settings number (`qf-settings-stop`)
//! writes number 1 over a layer, or exports without it, and says nothing. No program
//! can ask it, and it reads no word that is left for it. Only a person knows which
//! copies of Strehl open a library. So a person says so once, and nobody else: no
//! desktop does it by starting. Where a layer was lost all the same, whoever notices
//! that takes the word back.
use crate::SETTINGS_WITH_DEBTS;
use anyhow::{Context, Result, ensure};
use serde_json::{Map, Value};
use std::path::{Path, PathBuf};

/// Its own file, in the library's root.
pub const LIBRARY_KEEPS: &str = "strehl-keeps.json";
/// Beside a photograph that the bench drew in its own store.
pub const MADE_BY_THE_BENCH: &str = "made-by-the-bench.json";
const NUMBER: &str = "settings_number";
const FORMAT: &str = "format";
const WHY_NOT: &str = "why_not";
/// The losses that a word was taken back for: photograph, and the settings found there.
const LOST: &str = "lost";
/// Format 1 was written by a desktop that only started. That is nobody's word.
const SAID_BY_A_PERSON: u64 = 2;

/// What the file says, with whatever else a later build wrote into it. One that does
/// not read says nothing.
fn said_in(file: &Path) -> Option<Map<String, Value>> {
    serde_json::from_slice(&std::fs::read(file).ok()?).ok()
}

fn number(said: &Map<String, Value>) -> u64 {
    let of = |key: &str| said.get(key).and_then(Value::as_u64).unwrap_or(0);
    match of(FORMAT) >= SAID_BY_A_PERSON {
        true => of(NUMBER),
        false => 0,
    }
}

/// The person says that every Strehl which opens the library `root` keeps
/// [`SETTINGS_WITH_DEBTS`], or takes that back. A higher number that stands there
/// stays, and so does whatever else the file says.
pub fn allow_layers(root: &Path, allow: bool) -> Result<()> {
    ensure!(root.is_dir(), "{} is not there", root.display());
    let file = root.join(LIBRARY_KEEPS);
    let mut said = said_in(&file).unwrap_or_default();
    let now = number(&said);
    let to = match allow {
        true => now.max(SETTINGS_WITH_DEBTS.into()),
        false => 1,
    };
    if now == to {
        return Ok(());
    }
    said.insert(FORMAT.into(), SAID_BY_A_PERSON.into());
    said.insert(NUMBER.into(), to.into());
    said.insert("said_by".into(), "a person".into());
    said.remove(WHY_NOT);
    write_over(&file, &serde_json::to_vec_pretty(&said)?)
}

/// Settings lost their layers to a program that does not know them. So the word of
/// the library is not true, whoever said it: it is taken back, with the reason. Once for
/// each loss: those same settings (`found`, their fingerprint) may lie there for long,
/// and a person who has looked into it and says the word again is not overruled.
pub(crate) fn take_the_word_back(edits: &Path, why: &str, found: &str) -> Result<()> {
    let Some(file) = nearest_word(&folder_of(edits)) else {
        return Ok(());
    };
    let Some(mut said) = said_in(&file).filter(|s| number(s) > 1) else {
        return Ok(());
    };
    let photo = folder_of(edits).join(edits.file_name().unwrap_or_default());
    let photo = photo.strip_prefix(file.parent().unwrap_or(&file));
    let photo = photo.unwrap_or(edits).to_string_lossy().replace('\\', "/");
    let mut losses = match said.remove(LOST) {
        Some(Value::Object(losses)) => losses,
        _ => Map::new(),
    };
    if losses.get(&photo).and_then(Value::as_str) == Some(found) {
        return Ok(());
    }
    losses.insert(photo, found.into());
    said.insert(LOST.into(), losses.into());
    said.insert(NUMBER.into(), 1.into());
    said.insert("said_by".into(), "Strehl".into());
    said.insert(WHY_NOT.into(), why.into());
    write_over(&file, &serde_json::to_vec_pretty(&said)?)
}

fn folder_of(edits: &Path) -> PathBuf {
    let folder = edits.parent().filter(|p| !p.as_os_str().is_empty());
    let folder = folder.unwrap_or(Path::new("."));
    std::fs::canonicalize(folder).unwrap_or_else(|_| folder.into())
}

/// The nearest word above a photograph counts.
fn nearest_word(folder: &Path) -> Option<PathBuf> {
    let mut words = folder.ancestors().map(|f| f.join(LIBRARY_KEEPS));
    words.find(|f| f.is_file())
}

/// The folder whose word counts for a photograph, if there is one.
pub fn whose_word_counts(edits: &Path) -> Option<String> {
    nearest_word(&folder_of(edits)).map(|file| place_of(&file))
}

/// Write a small file beside its place and move it there whole.
pub(crate) fn write_over(file: &Path, bytes: &[u8]) -> Result<()> {
    use std::io::Write;
    let mut part = file.as_os_str().to_owned();
    part.push(format!(".{}.part", std::process::id()));
    let part = PathBuf::from(part);
    let written = std::fs::File::create(&part)
        .and_then(|mut f| f.write_all(bytes).and_then(|()| f.sync_all()))
        .and_then(|()| std::fs::rename(&part, file));
    if written.is_err() {
        let _ = std::fs::remove_file(&part);
    }
    written.with_context(|| format!("writing {}", file.display()))
}

/// Refuse to write settings of the number `needs` beside a photograph where no person
/// has said that every Strehl which opens its library keeps it.
/// `store`: the bench's own folder (`BENCH_STORE`). A photograph that the bench drew
/// there itself, and marked so, is no library's.
pub fn refuse_unless_kept(edits: &Path, store: Option<&Path>, needs: u32) -> Result<()> {
    let folder = folder_of(edits);
    let nearest = nearest_word(&folder);
    let said = nearest.as_ref().and_then(|f| said_in(f));
    let says = said.as_ref().map(number);
    let own = store.and_then(|s| std::fs::canonicalize(s).ok());
    let own = own.is_some_and(|s| folder.starts_with(s));
    let own = own && nearest.is_none() && folder.join(MADE_BY_THE_BENCH).is_file();
    let why_not = said.as_ref().and_then(|s| s.get(WHY_NOT)?.as_str());
    ensure!(
        own || says >= Some(needs.into()),
        "No person has said that layers may be laid in this library: {}. A Strehl that does not know \
         them, as an older one that is installed, would write over the layer or export without it, \
         and say nothing, and no program can find out whether one is used here. Ask the person. In \
         a window with STREHL_EDIT_HISTORY=on, on this library: Develop, Versions, Allow layers. \
         Nothing was changed",
        match (&nearest, says) {
            (Some(file), Some(_)) if why_not.is_some() => format!(
                "{LIBRARY_KEEPS} in {} says no, for {}",
                place_of(file),
                why_not.unwrap_or_default()
            ),
            (Some(file), Some(0)) =>
                format!("{LIBRARY_KEEPS} in {} is no person's word", place_of(file)),
            (Some(file), Some(n)) => format!("{LIBRARY_KEEPS} in {} says {n}", place_of(file)),
            (Some(file), None) => format!("{LIBRARY_KEEPS} in {} does not read", place_of(file)),
            _ => format!("there is no {LIBRARY_KEEPS} in the photograph's folder or above it"),
        }
    );
    Ok(())
}

/// The folder of a file as a person writes it, without Windows' own prefix.
fn place_of(file: &Path) -> String {
    let folder = file.parent().unwrap_or(file).display().to_string();
    folder.trim_start_matches(r"\\?\").to_owned()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn says(root: &Path, text: &str) {
        std::fs::write(root.join(LIBRARY_KEEPS), text).unwrap();
    }

    fn may(edits: &Path, store: Option<&Path>, needs: u32) -> String {
        let may = refuse_unless_kept(edits, store, needs);
        may.map_or_else(|why| why.to_string(), |()| "yes".into())
    }

    #[test]
    fn only_a_persons_word_opens_a_library() {
        let library = tempfile::tempdir().unwrap();
        let (root, run) = (library.path(), library.path().join("a run/session-output"));
        std::fs::create_dir_all(&run).unwrap();
        let edits = run.join("photograph.strehl-edits.json");
        let why = |needs| may(&edits, None, needs);
        assert!(
            why(2).contains("there is no strehl-keeps.json"),
            "{}",
            why(2)
        );
        for (text, then) in [
            // What a desktop of the fourth round wrote by starting.
            (
                "{\"format\": 1, \"settings_number\": 2}",
                "no person's word",
            ),
            ("{\"settings_number\": 3}", "no person's word"),
            ("{\"format\": 2, \"settings_number\": 1}", "says 1"),
            (
                "{\"format\": 2, \"settings_number\": \"3\"}",
                "no person's word",
            ),
            ("half of it {", "does not read"),
        ] {
            says(root, text);
            assert!(why(2).contains(then), "{text}: {}", why(2));
            assert!(why(2).contains("Allow layers"), "the way out is named");
        }
        allow_layers(root, true).unwrap();
        assert_eq!((why(2), why(3)), ("yes".into(), "yes".into()));
        says(root, "{\"format\": 2, \"settings_number\": 2}");
        assert_eq!(why(2), "yes");
        assert!(why(3).contains("says 2"), "{}", why(3));
        // One nearer to the photograph counts before one further up.
        says(&run, "{\"format\": 2, \"settings_number\": 1}");
        allow_layers(root, true).unwrap();
        assert!(why(2).contains("says 1"), "{}", why(2));
    }

    #[test]
    fn a_word_is_taken_back_and_nothing_else_is_lost() {
        let library = tempfile::tempdir().unwrap();
        let root = library.path();
        let edits = root.join("photograph.strehl-edits.json");
        let read = || std::fs::read_to_string(root.join(LIBRARY_KEEPS)).unwrap();
        let higher = "{\"format\":3,\"settings_number\":4,\"x\":[1]}";
        says(root, higher);
        allow_layers(root, true).unwrap();
        assert_eq!(read(), higher);
        says(root, "{\"settings_number\": 1, \"later\": \"word\"}");
        allow_layers(root, true).unwrap();
        assert_eq!(may(&edits, None, 3), "yes");
        allow_layers(root, false).unwrap();
        assert!(may(&edits, None, 2).contains("says 1"));
        allow_layers(root, true).unwrap();
        take_the_word_back(&edits, "a layer was lost", "a").unwrap();
        assert!(may(&edits, None, 2).contains("says no, for a layer was lost"));
        assert!(read().contains("\"later\": \"word\""));
        // A person may look into it and say it again.
        allow_layers(root, true).unwrap();
        assert_eq!(may(&edits, None, 3), "yes");
        // The same loss does not overrule that; the next one does.
        take_the_word_back(&edits, "a layer was lost", "a").unwrap();
        assert_eq!(may(&edits, None, 3), "yes");
        take_the_word_back(&edits, "a layer was lost", "b").unwrap();
        assert!(may(&edits, None, 2).contains("says no"));
        allow_layers(root, true).unwrap();
        assert_eq!(std::fs::read_dir(root).unwrap().count(), 1, "no part stays");
        allow_layers(&root.join("not there"), true).unwrap_err();
        assert!(!root.join("not there").exists());
    }

    #[test]
    fn only_what_the_bench_drew_in_its_store_is_exempt() {
        let dir = tempfile::tempdir().unwrap();
        let (store, other) = (dir.path().join("store"), dir.path().join("store-2"));
        for folder in [&store, &other] {
            std::fs::create_dir_all(folder.join("a")).unwrap();
        }
        let edits = |folder: &Path| folder.join("a/photograph.strehl-edits.json");
        // O3: a store that lies above a library exempts nothing by that.
        assert_ne!(may(&edits(&store), Some(&store), 2), "yes");
        for folder in [&store, &other] {
            std::fs::write(folder.join("a").join(MADE_BY_THE_BENCH), "{}").unwrap();
        }
        assert_eq!(may(&edits(&store), Some(&store), 2), "yes");
        assert_ne!(may(&edits(&other), Some(&store), 2), "yes");
        assert_ne!(may(&edits(&store), None, 2), "yes");
        // A word that says less counts there too.
        says(&store, "{\"format\": 2, \"settings_number\": 1}");
        assert_ne!(may(&edits(&store), Some(&store), 2), "yes");
    }
}

//! Which settings number the desktops of a library keep (P2 part c, the fourth
//! round). A desktop of before the stop for a newer number (`qf-settings-stop`)
//! would write settings number 1 over a layer, or export without it, and say
//! nothing. Nobody can ask such a desktop. So one that has the stop leaves its word
//! in the library, and whoever writes a layer from outside looks for that word.
use crate::SETTINGS_WITH_DEBTS;
use anyhow::{Context, Result, ensure};
use serde_json::{Map, Value};
use std::path::{Path, PathBuf};

/// Its own file, in the library's root.
pub const LIBRARY_KEEPS: &str = "strehl-keeps.json";
const NUMBER: &str = "settings_number";

/// What the file says, with whatever else a later build wrote into it. One that does
/// not read says nothing.
fn said_in(file: &Path) -> Option<Map<String, Value>> {
    serde_json::from_slice(&std::fs::read(file).ok()?).ok()
}

fn number(said: &Map<String, Value>) -> u64 {
    said.get(NUMBER).and_then(Value::as_u64).unwrap_or(0)
}

/// A desktop that opened the library `root` says that it keeps
/// [`SETTINGS_WITH_DEBTS`]. A higher number that stands there stays. A folder that
/// is not there is not made.
pub fn say_what_is_kept(root: &Path) -> Result<()> {
    let file = root.join(LIBRARY_KEEPS);
    let mut said = said_in(&file).unwrap_or_default();
    if !root.is_dir() || number(&said) >= u64::from(SETTINGS_WITH_DEBTS) {
        return Ok(());
    }
    said.insert("format".into(), 1.into());
    said.insert(NUMBER.into(), SETTINGS_WITH_DEBTS.into());
    write_over(&file, &serde_json::to_vec_pretty(&said)?)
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

/// Refuse to write settings of the number `needs` beside a photograph whose library
/// nobody opened with a desktop that keeps it. The nearest word above the photograph counts.
/// `store`: a folder of the bench's own (`BENCH_STORE`), which no desktop opens.
pub fn refuse_unless_kept(edits: &Path, store: Option<&Path>, needs: u32) -> Result<()> {
    let folder = edits.parent().filter(|p| !p.as_os_str().is_empty());
    let folder = folder.unwrap_or(Path::new("."));
    let folder = std::fs::canonicalize(folder).unwrap_or_else(|_| folder.into());
    let words = folder.ancestors().map(|f| f.join(LIBRARY_KEEPS));
    let nearest = words.into_iter().find(|f| f.is_file());
    let says = nearest
        .as_ref()
        .and_then(|f| said_in(f))
        .map(|s| number(&s));
    let own = store.and_then(|s| std::fs::canonicalize(s).ok());
    let own = nearest.is_none() && own.is_some_and(|s| folder.starts_with(s));
    ensure!(
        own || says >= Some(needs.into()),
        "No desktop has said that it keeps a layer in this library: {}. One that does not, as an \
         older Strehl that is installed, would write over the layer or export without it, and say \
         nothing. Open this library once with a Strehl that keeps settings number {needs}, with \
         STREHL_EDIT_HISTORY=on. Nothing was changed",
        match (&nearest, says) {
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

    #[test]
    fn a_library_is_asked_what_its_desktops_keep() {
        let library = tempfile::tempdir().unwrap();
        let (root, run) = (library.path(), library.path().join("a run/session-output"));
        std::fs::create_dir_all(&run).unwrap();
        let edits = run.join("photograph.strehl-edits.json");
        let why = || refuse_unless_kept(&edits, None, 2).unwrap_err().to_string();
        assert!(why().contains("there is no strehl-keeps.json"), "{}", why());
        says(root, "{\"format\": 1, \"settings_number\": 1}");
        assert!(why().contains("says 1"), "{}", why());
        says(root, "half of it {");
        assert!(why().contains("does not read"), "{}", why());
        say_what_is_kept(root).unwrap();
        refuse_unless_kept(&edits, None, 2).unwrap();
        refuse_unless_kept(&edits, None, 3).unwrap();
        says(root, "{\"settings_number\": 2}");
        refuse_unless_kept(&edits, None, 2).unwrap();
        let more = refuse_unless_kept(&edits, None, 3).unwrap_err().to_string();
        assert!(more.contains("keeps settings number 3"), "{more}");
        // One nearer to the photograph counts before one further up.
        says(&run, "{\"settings_number\": 1}");
        assert!(why().contains("says 1"), "{}", why());
    }

    #[test]
    fn a_number_is_never_lowered_and_nothing_else_is_lost() {
        let library = tempfile::tempdir().unwrap();
        let root = library.path();
        let read = || std::fs::read_to_string(root.join(LIBRARY_KEEPS)).unwrap();
        for higher in [
            "{\"settings_number\": 3}",
            "{\"settings_number\":4,\"x\":[1]}",
        ] {
            says(root, higher);
            say_what_is_kept(root).unwrap();
            assert_eq!(read(), higher);
        }
        says(root, "{\"settings_number\": 1, \"later\": \"word\"}");
        say_what_is_kept(root).unwrap();
        assert!(
            read().contains("\"settings_number\": 3") && read().contains("\"later\": \"word\"")
        );
        assert_eq!(std::fs::read_dir(root).unwrap().count(), 1, "no part stays");
        say_what_is_kept(&root.join("not there")).unwrap();
        assert!(!root.join("not there").exists());
    }

    #[test]
    fn a_store_of_the_benchs_own_is_exempt_and_nothing_beside_it() {
        let dir = tempfile::tempdir().unwrap();
        let (store, other) = (dir.path().join("store"), dir.path().join("store-2"));
        for folder in [&store, &other] {
            std::fs::create_dir_all(folder.join("a")).unwrap();
        }
        let edits = |folder: &Path| folder.join("a/photograph.strehl-edits.json");
        refuse_unless_kept(&edits(&store), Some(&store), 2).unwrap();
        refuse_unless_kept(&edits(&other), Some(&store), 2).unwrap_err();
        refuse_unless_kept(&edits(&store), None, 2).unwrap_err();
        // A word that says less counts there too.
        says(&store, "{\"settings_number\": 1}");
        refuse_unless_kept(&edits(&store), Some(&store), 2).unwrap_err();
    }
}

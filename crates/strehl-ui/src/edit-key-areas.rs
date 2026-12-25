//! The key areas' file beside a photograph's edits (lane qf-keyarea,
//! engineering rule 56), saved as the plate's is: a file this session did not
//! read is never deleted or written over, and fields a later build wrote are
//! kept.
use super::{SideSave, SpotsBasis, SpotsLoad, read_bounded, sha256_hex, write_json_atomic};
use std::path::Path;
use strehl_edit::{DevelopmentRecipe, KeyAreasFile, key_areas_path, lost_key_choice_words};

const LIMIT: usize = 256 * 1024;

/// The load warning when the areas' file cannot be used here.
pub(crate) const UNREAD_AREAS_WARNING: &str = "The key areas' file beside this photograph could not be \
     read (a damaged file, or one from a newer build). The photograph opens with the key acting \
     everywhere; the file is kept as it was, and no area can be kept or made black here until a \
     build that reads it opens it.";

/// The tool's words while the areas' file cannot be used.
pub(crate) const UNREAD_AREAS_STATUS: &str = "This photograph's key areas could not be read and are kept as they were: no area can be set here.";

/// The load warning when the areas' file has no readable edits beside it.
pub(crate) const ORPHAN_AREAS_WARNING: &str = "Key areas were found beside this photograph without its \
     edits file (removed, or unreadable). They are kept on disk as they are and not applied; put the \
     edits file back to use them.";

/// The tool's words while the areas' file has no edits file.
pub(crate) const ORPHAN_AREAS_STATUS: &str = "Key areas lie beside this photograph without its edits file. They are kept and not applied: no area can be set here.";

/// The words when another program changed the areas' file while the
/// photograph was open.
pub(crate) const AREAS_CHANGED_ELSEWHERE: &str = "The key areas' file beside this photograph was changed \
     by another program after the photograph was opened. Nothing was saved and that file is kept as \
     it is; your edits are kept for recovery. Open another photograph and then this one again: your \
     edits come back and are saved, with your areas, over the other program's file.";

fn parse(bytes: &[u8]) -> anyhow::Result<KeyAreasFile> {
    let file: KeyAreasFile = serde_json::from_slice(bytes)?;
    file.validate()?;
    Ok(file)
}

fn areas_bytes(file: &KeyAreasFile) -> anyhow::Result<Vec<u8>> {
    file.validate()?;
    let bytes = serde_json::to_vec_pretty(file)?;
    anyhow::ensure!(
        bytes.len() <= LIMIT,
        "The key areas exceed their file's size limit"
    );
    Ok(bytes)
}

/// A new file's contents; `None` without areas.
fn plain_bytes(file: &KeyAreasFile) -> anyhow::Result<Option<Vec<u8>>> {
    (!file.areas.is_empty())
        .then(|| areas_bytes(file))
        .transpose()
}

/// Give `recipe` the file's choices; the words for each one left out because
/// its region is another now.
fn give(file: KeyAreasFile, recipe: &mut DevelopmentRecipe) -> Vec<String> {
    file.give(recipe)
        .into_iter()
        .map(|(choice, name)| lost_key_choice_words(choice, &name))
        .collect()
}

/// The areas' file at opening: applied with readable edits; held (kept, not
/// applied) when it cannot be read or its edits file is missing. A choice
/// whose region an older build removed, or replaced or moved (then it is said
/// in `warnings`), goes with the next save.
pub(super) fn open_key_areas(
    edits: &Path,
    edits_read: bool,
    recipe: &mut DevelopmentRecipe,
    warnings: &mut Vec<String>,
) -> SpotsLoad {
    let path = key_areas_path(edits);
    recipe.key_areas.clear();
    if !path.exists() {
        return SpotsLoad {
            basis: SpotsBasis::Absent,
            ..Default::default()
        };
    }
    let held = |status: &str| SpotsLoad {
        basis: SpotsBasis::Held,
        held: Some(status.into()),
        ..Default::default()
    };
    let read = read_bounded(&path, LIMIT).and_then(|b| Ok((parse(&b)?, sha256_hex(&b))));
    match read {
        Err(_) => {
            warnings.push(UNREAD_AREAS_WARNING.into());
            held(UNREAD_AREAS_STATUS)
        }
        Ok(_) if !edits_read => {
            warnings.push(ORPHAN_AREAS_WARNING.into());
            held(ORPHAN_AREAS_STATUS)
        }
        Ok((file, hash)) => {
            warnings.extend(give(file, recipe));
            SpotsLoad {
                basis: SpotsBasis::Read(hash),
                ..Default::default()
            }
        }
    }
}

/// Write, replace or remove the areas' file beside `recipe_file` only when it
/// is the file `basis` knows (or holds what is written). Planned only, as
/// [`super::plan_relief`]. A file with a later build's fields is rewritten
/// with them, and kept without areas when the last one goes.
pub(super) fn plan_key_areas(
    recipe_file: &Path,
    recipe: &DevelopmentRecipe,
    basis: &SpotsBasis,
) -> anyhow::Result<SideSave> {
    let path = key_areas_path(recipe_file);
    let new = KeyAreasFile::of(recipe);
    let current = match read_bounded(&path, LIMIT) {
        Ok(bytes) => Some(Some(bytes)),
        Err(_) if !path.exists() => None,
        Err(_) => Some(None),
    };
    let read = match &current {
        Some(Some(bytes)) => parse(bytes).ok(),
        _ => None,
    };
    if !matches!(basis, SpotsBasis::Held)
        && let (Some(Some(bytes)), Some(file)) = (&current, &read)
        && file.areas == new.areas
    {
        return Ok(SideSave::adopt(path, SpotsBasis::Read(sha256_hex(bytes))));
    }
    let plain = plain_bytes(&new)?;
    let ours = match (basis, &current) {
        (SpotsBasis::Held, _) => false,
        (_, None) => true,
        (_, Some(None)) => false,
        (SpotsBasis::Read(hash), Some(Some(bytes))) => {
            *hash == sha256_hex(bytes) || plain.as_ref() == Some(bytes)
        }
        (_, Some(Some(bytes))) => plain.as_ref() == Some(bytes),
    };
    if !ours {
        anyhow::ensure!(plain.is_none(), "{AREAS_CHANGED_ELSEWHERE}");
        return Ok(SideSave::none(path));
    }
    let want = match read.filter(|file| !file.extra.is_empty()) {
        Some(mut file) => {
            file.areas = new.areas;
            Some(areas_bytes(&file)?)
        }
        None => plain,
    };
    Ok(SideSave::write(path, current, want))
}

/// Replace the areas' file beside `recipe_file` (a recovery record), or
/// remove it without areas; a file this build cannot read is kept.
pub(crate) fn save_key_areas(recipe_file: &Path, recipe: &DevelopmentRecipe) -> anyhow::Result<()> {
    let file = KeyAreasFile::of(recipe);
    let path = key_areas_path(recipe_file);
    if path.exists() && read(&path).is_err() {
        anyhow::ensure!(file.areas.is_empty(), "{UNREAD_AREAS_STATUS}");
        return Ok(());
    }
    let Some(bytes) = plain_bytes(&file)? else {
        return match std::fs::remove_file(&path) {
            Err(error) if error.kind() != std::io::ErrorKind::NotFound => Err(error.into()),
            _ => Ok(()),
        };
    };
    write_json_atomic(&path, &bytes)
}

/// Write the areas' file beside a newly written recipe file (a copy: never
/// replaces a file). Nothing without areas.
pub(crate) fn write_new_key_areas(recipe_file: &Path, file: &KeyAreasFile) -> anyhow::Result<()> {
    let Some(bytes) = plain_bytes(file)? else {
        return Ok(());
    };
    let mut file = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(key_areas_path(recipe_file))?;
    std::io::Write::write_all(&mut file, &bytes)?;
    file.sync_all()?;
    Ok(())
}

fn read(path: &Path) -> anyhow::Result<KeyAreasFile> {
    parse(&read_bounded(path, LIMIT)?)
}

/// Give `recipe` the areas saved beside `recipe_file`, none when there is no
/// file; the words for each choice left out because its region is another now.
pub(crate) fn load_key_areas(
    recipe_file: &Path,
    recipe: &mut DevelopmentRecipe,
) -> anyhow::Result<Vec<String>> {
    let path = key_areas_path(recipe_file);
    recipe.key_areas.clear();
    if !path.exists() {
        return Ok(Vec::new());
    }
    Ok(give(read(&path)?, recipe))
}

#[cfg(test)]
#[path = "edit-key-areas-tests.rs"]
mod tests;
